from __future__ import annotations

import asyncio
import json
import math
import os
import statistics
import tempfile
import time
from pathlib import Path

import httpx


async def run_benchmark(app, runs: int, async_engine) -> dict[str, object]:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://fs09.local") as client:
        password = "FS09-Benchmark-Only-Password!234"
        user = await client.post("/users", json={"name": "Synthetic FS09 Benchmark", "email": "fs09-benchmark@example.com", "password": password})
        if user.status_code != 201:
            raise RuntimeError(f"Could not create benchmark identity: {user.status_code} {user.text}")
        token_response = await client.post("/auth/token", data={"username": "fs09-benchmark@example.com", "password": password})
        if token_response.status_code != 200:
            raise RuntimeError(f"Could not authenticate benchmark identity: {token_response.status_code} {token_response.text}")
        headers = {"Authorization": f"Bearer {token_response.json()['access_token']}"}
        created = await client.post("/tickets", headers=headers, json={
            "title": "Wireless network has no internet",
            "description": "Synthetic performance test; Wi-Fi connects but external pages do not load.",
            "owner_id": user.json()["id"],
            "priority": "normal",
        })
        if created.status_code != 201:
            raise RuntimeError(f"Could not create benchmark ticket: {created.status_code} {created.text}")
        ticket_id = created.json()["id"]
        cold_started = time.perf_counter()
        warm = await client.post(f"/ai/similar-tickets/{ticket_id}", headers=headers)
        cold_ms = (time.perf_counter() - cold_started) * 1000
        if warm.status_code != 200:
            raise RuntimeError(f"Index-build request failed: {warm.status_code} {warm.text}")

        timings = []
        for _ in range(runs):
            started = time.perf_counter()
            response = await client.post(f"/ai/similar-tickets/{ticket_id}", headers=headers)
            timings.append((time.perf_counter() - started) * 1000)
            if response.status_code != 200:
                raise RuntimeError(f"Benchmark request failed: {response.status_code} {response.text}")
    await async_engine.dispose()
    sorted_times = sorted(timings)
    p95 = sorted_times[max(0, math.ceil(0.95 * len(sorted_times)) - 1)]
    return {
        "provider": "mock",
        "vector_store": "sqlite",
        "request_count": runs,
        "cold_index_build_request_ms": round(cold_ms, 2),
        "comparison": "first request builds the local index; p95 below is for the warmed persistent index",
        "median_ms": round(statistics.median(timings), 2),
        "p95_ms": round(p95, 2),
        "max_ms": round(max(timings), 2),
        "target_ms": 1500,
        "target_met": p95 < 1500,
    }


def main() -> int:
    runs = int(os.getenv("FS09_BENCHMARK_RUNS", "30"))
    if runs < 20:
        raise ValueError("Use at least 20 requests for the p95 sample.")
    with tempfile.TemporaryDirectory(prefix="fs09-profile-") as temp_dir:
        root = Path(temp_dir)
        os.environ["DATABASE_URL"] = f"sqlite:///{(root / 'app.sqlite3').as_posix()}"
        os.environ["JWT_SECRET_KEY"] = "fs09-benchmark-only-synthetic-secret-123456789"
        os.environ["FS09_EMBEDDING_PROVIDER"] = "mock"
        os.environ["FS09_VECTOR_STORE"] = "sqlite"
        os.environ["FS09_VECTOR_DB_PATH"] = str(root / "vectors.sqlite3")

        from app.database import Base, async_engine, engine
        from app.main import app

        Base.metadata.create_all(engine)
        report = asyncio.run(run_benchmark(app, runs, async_engine))
        engine.dispose()
        output = Path(__file__).resolve().parents[1] / "evaluation" / "fs09_latency.json"
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(report, indent=2))
        print(f"Saved report: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

