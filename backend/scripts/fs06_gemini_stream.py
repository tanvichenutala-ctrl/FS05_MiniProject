import asyncio
import os
import sys

from google import genai
from google.genai import types


API_KEY = os.environ.get("GEMINI_API_KEY")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

SYSTEM_PROMPT = (
    "You are a support assistant. Summarize the fictional support request "
    "in two short sentences. Do not invent details."
)
USER_MESSAGE = (
    "A fictional employee at Northstar Design cannot access the office printer. "
    "They have already restarted the printer and checked that it is connected."
)


def stream_sync(client: genai.Client) -> None:
    print("\nSynchronous Gemini stream:")
    for chunk in client.models.generate_content_stream(
        model=MODEL,
        contents=USER_MESSAGE,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=120,
        ),
    ):
        print("Received chunk:", repr(chunk))
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print("\n")


async def stream_async(client: genai.Client) -> None:
    print("\nAsynchronous Gemini stream:")
    stream = await client.aio.models.generate_content_stream(
        model=MODEL,
        contents=USER_MESSAGE,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            max_output_tokens=120,
        ),
    )
    async for chunk in stream:
        print("Received chunk:", repr(chunk))
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print("\n")


async def main() -> None:
    if not API_KEY:
        print("GEMINI_API_KEY is not set. No Gemini request was made.")
        sys.exit(1)

    client = genai.Client(api_key=API_KEY)

    try:
        stream_sync(client)
        await stream_async(client)
    except Exception as error:
        print(f"Gemini request failed: {type(error).__name__}: {error}")
        sys.exit(1)
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(main())
