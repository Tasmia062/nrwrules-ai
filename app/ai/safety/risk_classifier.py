HIGH_RISK_KEYWORDS = [
    "bleeding",
    "severe pain",
    "no movement",
    "fainting",
    "fever",
    "high blood pressure",
    "water broke",
    "contractions",
    "vision loss"
]

def classify_risk(message: str) -> str:
    text = message.lower()
    for kw in HIGH_RISK_KEYWORDS:
        if kw in text:
            return "high"
    return "normal"
