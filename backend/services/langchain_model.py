import os

from langchain_openai import ChatOpenAI

from services.langchain_prompts import (
    DETAIL_EXTRACTION_PROMPT,
    DetailExtractionOutput,
)


def extract_details_with_langchain(customer_reply):
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "replace-me":
        return None

    model = ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=0,
        api_key=api_key,
    ).with_structured_output(DetailExtractionOutput)

    return (
        DETAIL_EXTRACTION_PROMPT
        | model
    ).invoke(
        {"customer_reply": customer_reply}
    ).model_dump()
