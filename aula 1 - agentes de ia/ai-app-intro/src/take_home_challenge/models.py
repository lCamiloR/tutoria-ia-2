from typing import TypedDict, Literal, Annotated
from langgraph.graph.message import AnyMessage, add_messages

class QuestionClassification(TypedDict):
    intent: Literal["f1", "aerospace engineering", "general"]

class ChallengeAgentState(TypedDict):
    # Raw question data
    question_content: str

    # Classification result
    classification: QuestionClassification | None

    # Generated content
    draft_response: str | None
    messages: Annotated[list[AnyMessage], add_messages]