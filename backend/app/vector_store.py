"""Local vector retrieval over synthetic, resolved-ticket knowledge examples."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from app.ai import mask_pii

BACKEND_ROOT = Path(__file__).resolve().parents[1]
CORPUS_PATH = BACKEND_ROOT / "data" / "fs09_resolved_tickets.json"
CORPUS_VERSION = "v1"
VECTOR_DIMENSIONS = 512
_INDEX_LOCK = threading.Lock()
_READY: set[str] = set()

# Small synonym map makes deterministic mock embeddings useful for repeatable
# training and evaluation, while live Gemini embeddings remain configurable.
SYNONYMS = {
    "wireless": "wifi", "internet": "network", "connectivity": "network", "connection": "network",
    "disconnects": "vpn", "dropped": "vpn", "remote": "vpn", "sign-in": "login", "signin": "login",
    "credential": "password", "locked": "password", "lockout": "password", "mail": "email",
    "outlook": "email", "quota": "mailbox", "storage": "mailbox", "display": "screen", "flickering": "screen",
    "flashes": "screen", "printer": "printer", "print": "printer", "toner": "printer",
    "installation": "install", "application": "software", "program": "software", "crashes": "crash",
    "startup": "slow", "boot": "slow", "overheats": "heat", "hot": "heat", "fan": "heat",
    "microphone": "audio", "headset": "audio", "sound": "audio", "mfa": "authenticator", "2fa": "authenticator",
}


def _provider_settings() -> tuple[str, str, str | None]:
    provider = os.getenv("FS09_EMBEDDING_PROVIDER", "mock").strip().lower()
    if provider not in {"mock", "gemini"}:
        raise ValueError("FS09_EMBEDDING_PROVIDER must be 'mock' or 'gemini'.")
    model = os.getenv("FS09_EMBEDDING_MODEL", "gemini-embedding-001").strip()
    key = os.getenv("GEMINI_API_KEY", "").strip() or None
    if provider == "gemini" and not key:
        raise RuntimeError("Set GEMINI_API_KEY to use live Gemini embeddings; mock mode needs no key.")
    return provider, model, key


def _namespace() -> str:
    provider, model, _ = _provider_settings()
    safe_model = re.sub(r"[^a-zA-Z0-9]+", "-", model).strip("-").lower()[:32]
    return f"fs09-{provider}-{safe_model}-{CORPUS_VERSION}"


def _mock_embedding(text: str) -> list[float]:
    normalized = re.sub(r"[^a-z0-9]+", " ", mask_pii(text).casefold())
    tokens = [SYNONYMS.get(token, token) for token in normalized.split()]
    features = tokens + [f"{left}_{right}" for left, right in zip(tokens, tokens[1:])]
    vector = [0.0] * VECTOR_DIMENSIONS
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        position = int.from_bytes(digest[:4], "little") % VECTOR_DIMENSIONS
        sign = 1.0 if digest[4] & 1 else -1.0
        vector[position] += sign
    magnitude = math.sqrt(sum(value * value for value in vector))
    if magnitude:
        vector = [value / magnitude for value in vector]
    return vector


def _embed(texts: list[str], task_type: str) -> list[list[float]]:
    provider, model, key = _provider_settings()
    safe_texts = [mask_pii(text) for text in texts]
    if provider == "mock":
        return [_mock_embedding(text) for text in safe_texts]

    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    response = client.models.embed_content(
        model=model,
        contents=safe_texts,
        config=types.EmbedContentConfig(task_type=task_type),
    )
    vectors = [list(item.values or []) for item in (response.embeddings or [])]
    if len(vectors) != len(safe_texts) or any(not vector for vector in vectors):
        raise RuntimeError("Gemini returned an incomplete embedding response.")
    return vectors


def _load_examples() -> list[dict[str, str]]:
    return json.loads(CORPUS_PATH.read_text(encoding="utf-8-sig"))


def _document(example: dict[str, str]) -> str:
    return f"{example['title']}. {example['problem']} Resolution: {example['resolution']}"


def _vector_db_path() -> Path:
    raw = os.getenv("FS09_VECTOR_DB_PATH", str(BACKEND_ROOT / "data" / "fs09_vectors.sqlite3"))
    path = Path(raw)
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def _sqlite_connection():
    connection = sqlite3.connect(_vector_db_path(), timeout=5)
    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS vector_documents (
                namespace TEXT NOT NULL,
                document_id TEXT NOT NULL,
                document TEXT NOT NULL,
                metadata_json TEXT NOT NULL,
                embedding_json TEXT NOT NULL,
                PRIMARY KEY (namespace, document_id)
            )
        """)
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _sqlite_count(namespace: str) -> int:
    with _sqlite_connection() as connection:
        return connection.execute("SELECT COUNT(*) FROM vector_documents WHERE namespace = ?", (namespace,)).fetchone()[0]


def _sqlite_upsert(namespace: str, examples: list[dict[str, str]], vectors: list[list[float]]) -> None:
    with _sqlite_connection() as connection:
        connection.executemany(
            "INSERT INTO vector_documents(namespace, document_id, document, metadata_json, embedding_json) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT(namespace, document_id) DO UPDATE SET document=excluded.document, metadata_json=excluded.metadata_json, embedding_json=excluded.embedding_json",
            [
                (namespace, item["id"], _document(item), json.dumps({"title": item["title"], "resolution": item["resolution"]}), json.dumps(vector))
                for item, vector in zip(examples, vectors, strict=True)
            ],
        )


def _chroma_collection(namespace: str):
    try:
        import chromadb
    except ImportError as exc:
        raise RuntimeError("Chroma mode requires the optional chromadb package on a supported Python runtime.") from exc
    raw_path = os.getenv("FS09_CHROMA_PATH", str(BACKEND_ROOT / "data" / "fs09_chroma"))
    path = Path(raw_path)
    if not path.is_absolute():
        path = BACKEND_ROOT / path
    path.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(path))
    return client.get_or_create_collection(name=namespace, metadata={"hnsw:space": "cosine"})


def _store_mode() -> str:
    mode = os.getenv("FS09_VECTOR_STORE", "sqlite").strip().lower()
    if mode not in {"sqlite", "chroma"}:
        raise ValueError("FS09_VECTOR_STORE must be 'sqlite' or 'chroma'.")
    return mode


def _ensure_index() -> tuple[str, str]:
    provider, model, _ = _provider_settings()
    namespace = _namespace()
    mode = _store_mode()
    configured_path = os.getenv("FS09_CHROMA_PATH" if mode == "chroma" else "FS09_VECTOR_DB_PATH", "")
    cache_key = f"{namespace}:{mode}:{configured_path}"
    with _INDEX_LOCK:
        if cache_key in _READY:
            return namespace, provider
        examples = _load_examples()
        ids = [item["id"] for item in examples]
        if mode == "chroma":
            collection = _chroma_collection(namespace)
            existing = set(collection.get(ids=ids)["ids"])
            missing = [item for item in examples if item["id"] not in existing]
            if missing:
                vectors = _embed([_document(item) for item in missing], "RETRIEVAL_DOCUMENT")
                collection.upsert(
                    ids=[item["id"] for item in missing],
                    documents=[_document(item) for item in missing],
                    metadatas=[{"title": item["title"], "resolution": item["resolution"]} for item in missing],
                    embeddings=vectors,
                )
        else:
            if _sqlite_count(namespace) < len(examples):
                vectors = _embed([_document(item) for item in examples], "RETRIEVAL_DOCUMENT")
                _sqlite_upsert(namespace, examples, vectors)
        _READY.add(cache_key)
    return namespace, provider


def search_similar_tickets(query_text: str, top_k: int = 3) -> dict[str, Any]:
    namespace, provider = _ensure_index()
    query_vector = _embed([query_text], "RETRIEVAL_QUERY")[0]
    if _store_mode() == "chroma":
        collection = _chroma_collection(namespace)
        result = collection.query(query_embeddings=[query_vector], n_results=top_k, include=["metadatas", "distances"])
        ids = result["ids"][0]
        distances = result["distances"][0]
        metadatas = result["metadatas"][0]
        items = [
            {"id": doc_id, "title": metadata["title"], "resolution": metadata["resolution"], "score": round(max(0.0, min(1.0, 1.0 - float(distance))), 4)}
            for doc_id, metadata, distance in zip(ids, metadatas, distances, strict=True)
        ]
        return {"provider": provider, "items": items}

    with _sqlite_connection() as connection:
        rows = connection.execute(
            "SELECT document_id, metadata_json, embedding_json FROM vector_documents WHERE namespace = ?",
            (namespace,),
        ).fetchall()
    ranked = []
    for doc_id, metadata_json, embedding_json in rows:
        vector = json.loads(embedding_json)
        if len(vector) != len(query_vector):
            continue
        cosine = sum(left * right for left, right in zip(query_vector, vector, strict=True))
        metadata = json.loads(metadata_json)
        ranked.append((cosine, doc_id, metadata))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    items = [
        {"id": doc_id, "title": metadata["title"], "resolution": metadata["resolution"], "score": round(max(0.0, min(1.0, score)), 4)}
        for score, doc_id, metadata in ranked[:top_k]
    ]
    return {"provider": provider, "items": items}

