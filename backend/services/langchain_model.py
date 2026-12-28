import logging
import os

from langchain_core.exceptions import OutputParserException
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_google_genai.chat_models import ChatGoogleGenerativeAIError

from services.langchain_prompts import (
    DETAIL_EXTRACTION_PROMPT,
    DetailExtractionOutput,
)

logger = logging.getLogger(__name__)


def extract_details_with_langchain(customer_reply):
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key or api_key == "replace-me":
        return None

    model = ChatGoogleGenerativeAI(
        model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
        api_key=api_key,
    ).with_structured_output(DetailExtractionOutput)

    try:
        return (
            DETAIL_EXTRACTION_PROMPT
            | model
        ).invoke(
            {"customer_reply": customer_reply}
        ).model_dump()
    except (ChatGoogleGenerativeAIError, OutputParserException) as error:
        logger.warning(
            "Gemini extraction failed; using deterministic fallback: %s",
            error,
        )
        return None
