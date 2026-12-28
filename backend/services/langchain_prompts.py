from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import PromptTemplate
from pydantic import BaseModel, Field


class DetailExtractionOutput(BaseModel):
    applianceProblem: str = Field(
        description="The appliance problem, or 'missing'",
    )
    addressLandmark: str = Field(
        description="The address landmark, or 'missing'",
    )
    preferredTimeSlot: str = Field(
        description="The preferred time slot, or 'missing'",
    )
    language: str = Field(
        description="One of en, hi, or mixed",
    )
    confidence: float = Field(
        ge=0,
        le=1,
        description="Confidence from 0 to 1",
    )


DETAIL_OUTPUT_PARSER = PydanticOutputParser(
    pydantic_object=DetailExtractionOutput,
)

DETAIL_EXTRACTION_PROMPT = PromptTemplate(
    input_variables=["customer_reply"],
    partial_variables={
        "format_instructions": DETAIL_OUTPUT_PARSER.get_format_instructions(),
    },
    template="""Extract repair details from this customer reply.

Customer reply:
{customer_reply}

Rules:
- Use 'missing' for a field that is absent.
- Never guess a missing field.
- Preserve uncertain time wording.
- Detect en, hi, or mixed language.
- Return only the requested structured JSON.

{format_instructions}
""",
)

RAG_PROMPT = PromptTemplate(
    input_variables=["question", "knowledge"],
    template="""Answer only from the supplied knowledge.

Question:
{question}

Knowledge:
{knowledge}

If the answer is not in the knowledge, say that it is unknown and route
the question to a human. Do not estimate or invent a price.
""",
)


def format_rag_prompt(question, knowledge):
    return RAG_PROMPT.format(question=question, knowledge=knowledge)
