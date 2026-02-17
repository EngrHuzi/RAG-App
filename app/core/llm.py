"""LLM interface using Google Gemini models."""
from functools import lru_cache
from typing import Any

from llama_index.core.llms import LLM
from llama_index.llms.gemini import Gemini

from app.config import get_settings
from app.utils.exceptions import LLMError
from app.utils.logging import get_logger

settings = get_settings()
logger = get_logger(__name__)


@lru_cache
def get_llm() -> LLM:
    """
    Get cached Gemini LLM.

    Returns:
        Configured Gemini LLM

    Raises:
        LLMError: If model initialization fails
    """
    try:
        logger.info(f"Loading Gemini model: {settings.llm_model}")

        if not settings.google_api_key:
            raise ValueError("GOOGLE_API_KEY is required for Gemini models")

        llm = Gemini(
            model=settings.llm_model,
            api_key=settings.google_api_key,
            temperature=0.1,
            max_tokens=2048,
        )

        logger.info("Gemini LLM loaded successfully")
        return llm

    except Exception as e:
        logger.error(f"Failed to load LLM: {e}")
        raise LLMError(f"Failed to initialize LLM: {e}") from e


async def complete(prompt: str, stream: bool = False) -> str | Any:
    """
    Generate completion for a prompt.

    Args:
        prompt: Input prompt
        stream: Whether to stream the response

    Returns:
        Completion text or streaming response
    """
    try:
        llm = get_llm()

        if stream:
            return llm.stream_complete(prompt)
        else:
            response = llm.complete(prompt)
            return response.text

    except Exception as e:
        logger.error(f"Failed to generate completion: {e}")
        raise LLMError(f"Failed to generate completion: {e}") from e


async def chat(messages: list[dict[str, str]], stream: bool = False) -> str | Any:
    """
    Generate chat response.

    Args:
        messages: List of chat messages with role and content
        stream: Whether to stream the response

    Returns:
        Response text or streaming response
    """
    try:
        from llama_index.core.llms import ChatMessage, MessageRole

        llm = get_llm()

        chat_messages = [
            ChatMessage(
                role=MessageRole(msg["role"]),
                content=msg["content"],
            )
            for msg in messages
        ]

        if stream:
            return llm.stream_chat(chat_messages)
        else:
            response = llm.chat(chat_messages)
            return response.message.content

    except Exception as e:
        logger.error(f"Failed to generate chat response: {e}")
        raise LLMError(f"Failed to generate chat response: {e}") from e
