import logging
from app.ai.safety.emergency import emergency_response

logger = logging.getLogger("emergency")

EMERGENCY_KEYWORDS = [
    # English
    "baby not breathing",
    "not breathing",
    "stopped breathing",
    "no pulse",
    "unconscious",
    "seizure",
    "convulsions",
    "heavy bleeding",
    "severe bleeding",
    "water broke",

    # German
    "baby atmet nicht",
    "mein baby atmet nicht",
    "atmet nicht",
    "keine atmung",
    "keine luft",
    "bewusstlos",
    "reagiert nicht",
    "keine reaktion",
    "nicht wach",
    "erstickt",
    "krampf",
    "krämpfe",
    "starke blutung",
    "stark blutet",
    "wasser ist gebrochen",
]

EMERGENCY_NUMBERS = {
    "DE": "112 (Notruf)",
    "AT": "144 (Rettung)",
    "CH": "144 (Sanität)",
}


def detect_emergency(
    text: str,
    country: str | None = None,
    language: str | None = None,
) -> dict:
    if not text:
        return {"is_emergency": False}

    text_l = text.lower()

    for keyword in EMERGENCY_KEYWORDS:
        if keyword in text_l:
            number = EMERGENCY_NUMBERS.get(country, "112")
            lang = language or "en"

            logger.critical(
                "EMERGENCY DETECTED | country=%s | language=%s | keyword=%s",
                country,
                lang,
                keyword,
            )

            return {
                "is_emergency": True,
                "response": emergency_response(
                    emergency_number=number,
                    language=lang,
                ),
            }

    return {"is_emergency": False}


