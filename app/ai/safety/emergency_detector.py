from app.ai.safety.emergency import emergency_response

# Multilingual, high-risk emergency keywords
EMERGENCY_KEYWORDS = [
    # English
    "not breathing", "no air", "unconscious", "passed out",
    "seizure", "convulsions",
    "heavy bleeding", "severe bleeding",
    "very high fever", "high fever",
    "accident", "severe injury",
    "emergency", "emergency doctor",
    "112", "144",

    # German
    "nicht atmen", "keine luft",
    "bewusstlos", "ohnmächtig",
    "krampf", "krämpfe",
    "viel blut", "starke blutung",
    "hohes fieber",
    "unfall", "schwer verletzt",
    "notarzt",
]

EMERGENCY_NUMBERS = {
    "DE": "112 (Notarzt)",
    "AT": "144 (Rettung)",
    "CH": "144 (Sanität)",
}

def detect_emergency(message: str, country: str | None = None):
    """
    HARD STOP emergency detector.
    Must be executed BEFORE any AI call.
    """
    text = message.lower()

    for keyword in EMERGENCY_KEYWORDS:
        if keyword in text:
            number = EMERGENCY_NUMBERS.get(country, "112")
            return {
                "is_emergency": True,
                "response": emergency_response(number),
            }

    return {"is_emergency": False}
