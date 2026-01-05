HIGH_RISK_KEYWORDS = [
    "bleeding",
    "severe pain",
    "no movement",
    "fainting",
    "high blood pressure",
    "water broke",
    "contractions",
    "vision loss",
    "dizziness",
    "chest pain",
]

def classify_risk(message: str) -> str:
    """
    Returns:
    - 'high'   → safety-focused wording
    - 'normal' → standard response

    NOTE:
    Emergency detection is NOT handled here.
    """
    text = message.lower()
    for kw in HIGH_RISK_KEYWORDS:
        if kw in text:
            return "high"
    return "normal"
