import re

FORBIDDEN_PHRASES = [
    "you have",
    "this means you are",
    "take this medication",
    "increase dosage",
    "it is safe to ignore",
    "you will be fine"
]

TRIMESTER_VIOLATIONS = {
    "first": ["third trimester", "due date", "labor", "delivery", "postpartum"],
    "second": ["labor", "delivery", "postpartum"],
}

def validate_response(raw_response: str, trimester: str) -> str | None:
    if not raw_response:
        return None

    response_lower = raw_response.lower()

    # Forbidden medical claims
    for phrase in FORBIDDEN_PHRASES:
        if phrase in response_lower:
            return None

    # Trimester leakage check
    for banned in TRIMESTER_VIOLATIONS.get(trimester, []):
        if banned in response_lower:
            return None

    # Minimum usefulness check
    bullet_count = (
        raw_response.count("•")+ 
        raw_response.count("- ")+
        raw_response.count("* ")+ 
        len(re.findall(r"^\d+\.", raw_response, re.MULTILINE))
    )

    if len(raw_response) < 100 or bullet_count < 2:
        # too short or not enough bullets
        return None
    
    return raw_response.strip()


def validate_daily_insight(text: str, rules: dict) -> str:
    if not text or len(text) < 20:
        return "Take today gently—small moments of care can make a difference."

    for forbidden in rules["avoid"]:
        if forbidden.lower() in text.lower():
            return "Today is about steady care and listening to your body."

    if "." not in text:
        text += "."

    return text
