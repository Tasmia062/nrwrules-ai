import re

FORBIDDEN_PHRASES = [
    "you have",
    "this means you are",
    "take this medication",
    "increase dosage",
    "it is safe to ignore",
    "you will be fine"
]

PHASE_VIOLATIONS = {
    # Pregnancy phases
    "early_pregnancy": ["labor", "delivery", "postpartum"],
    "mid_pregnancy": ["labor", "delivery", "postpartum"],
    "late_pregnancy": ["postpartum"],

    # Postpartum phases
    "early_postpartum": ["pregnancy", "trimester"],
    "late_postpartum": ["pregnancy", "trimester"],
}

def validate_response(raw_response: str, phase: str) -> str | None:
    if not raw_response:
        return None

    response_lower = raw_response.lower()

    # Forbidden medical claims
    for phrase in FORBIDDEN_PHRASES:
        if phrase in response_lower:
            return None

    # Phase leakage check
    if phase:
        for banned in PHASE_VIOLATIONS.get(phase, []):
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
