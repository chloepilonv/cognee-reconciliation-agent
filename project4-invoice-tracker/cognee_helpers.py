"""Cognee knowledge graph retriever — LLM reasoning via GraphCompletionRetriever."""

import os
import sys
import asyncio
import pathlib

# Add parent dir so we can import custom_retriever
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from custom_retriever import GraphCompletionRetrieverWithUserPrompt


def get_retriever():
    system_prompt_path = pathlib.Path(
        os.path.join(pathlib.Path(__file__).parent, "..", "prompts", "system_prompt.txt")
    ).resolve()
    return GraphCompletionRetrieverWithUserPrompt(
        user_prompt_filename="user_prompt.txt",
        system_prompt_path=str(system_prompt_path),
        top_k=25,
    )


def ask_cognee_sync(question: str) -> str:
    """Run cognee query in a fresh event loop to avoid conflicts with Streamlit."""
    import nest_asyncio
    nest_asyncio.apply()

    async def _query():
        retriever = get_retriever()
        result = await retriever.get_completion(query=question)
        return result[0]

    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(_query())
    finally:
        loop.close()
