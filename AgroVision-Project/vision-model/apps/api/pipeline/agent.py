"""Micro-agent decision — diagram stage: 'Micro-agent decision
(Proceed with_flags / pause? sig-check)' and 'Confidence sufficient?'.

Pure decision logic, no model required: takes the classification +
detection confidences and decides whether to proceed to RAG/LLM, or
send the farmer back to recapture rather than guess.
"""
from dataclasses import dataclass

CONFIDENCE_THRESHOLD = 0.65


@dataclass
class AgentDecision:
    proceed: bool
    reason: str | None = None


def decide(classification_confidence: float, detection_confidence: float | None = None) -> AgentDecision:
    """detection_confidence is optional — some diseases (e.g. blights)
    are diagnosed from classification alone, without a bounding box."""
    confidences = [classification_confidence]
    if detection_confidence is not None:
        confidences.append(detection_confidence)

    weakest = min(confidences)
    if weakest < CONFIDENCE_THRESHOLD:
        return AgentDecision(
            proceed=False,
            reason=(
                f"Confidence {weakest:.0%} is below the "
                f"{CONFIDENCE_THRESHOLD:.0%} threshold — flagging for retake "
                "rather than risking a wrong diagnosis."
            ),
        )
    return AgentDecision(proceed=True)
