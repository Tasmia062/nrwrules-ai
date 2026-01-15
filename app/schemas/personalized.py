from enum import Enum

class AITone(str, Enum):
    EMPATHETIC = "empathetic"
    CALM_AND_REASSURING = "calm_and_reassuring"
    MOTIVATIONAL = "motivational"
    NEUTRAL = "neutral"
    FRIENDLY_MAMA = "friendly_mama"
    PROFESSIONAL = "professional"
    SPIRITUAL_AND_MINDFUL = "spiritual_and_mindful"

class SupportType(str, Enum):
    EMOTIONAL = "emotional"
    INFORMATIONAL = "informational"
    PRACTICAL = "practical"
    REASSURANCE = "reassurance"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]