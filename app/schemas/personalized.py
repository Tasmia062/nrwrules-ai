from enum import Enum

class AITone(str, Enum):
    EMPATHETIC = "empathetic"
    CALM = "calm"   
    REASSURING = "reassuring"
    MOTIVATIONAL = "motivational"
    NEUTRAL = "neutral"
    FRIENDLY_MAMA = "friendly_mama"
    PROFESSIONAL = "professional"
    SPIRITUAL = "spiritual"
    MINDFUL = "mindful"

class SupportType(str, Enum):
    BALANCED = "balanced"
    EMOTIONAL = "emotional"
    INFORMATIONAL = "informational"
    PRACTICAL = "practical"
    REASSURANCE = "reassurance"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]