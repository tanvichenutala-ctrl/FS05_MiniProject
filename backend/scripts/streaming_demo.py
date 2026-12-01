"""Show both synchronous SDK streaming and the async stream used by FastAPI."""

import asyncio

from app.ai import stream_chat, stream_chat_sync


def main() -> None:
    prompt = "How should I handle a synthetic laptop connectivity ticket?"
    print("Synchronous stream:")
    for chunk in stream_chat_sync(prompt):
        print(chunk, end="", flush=True)
    print("\n\nAsynchronous stream:")

    async def run_async() -> None:
        async for chunk in stream_chat(prompt):
            print(chunk, end="", flush=True)
        print()

    asyncio.run(run_async())


if __name__ == "__main__":
    main()
