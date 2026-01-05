def pregnancy_insights_by_week(week: int) -> dict:
    if 1 <= week <= 12:
        return {
            "mode": "pregnancy",
            "phase": "first trimester",
            "focus": [
                "early fetal development",
                "fatigue and nausea",
                "nutrition and supplements",
                "emotional reassurance"
            ],
            "tone": "reassuring, gentle, educational",
            "avoid": ["labor", "delivery", "postpartum"],
            "insight_intent": "gentle reassurance and body awareness"
        }

    elif 13 <= week <= 27:
        return {
            "mode": "pregnancy",
            "phase": "second trimester",
            "focus": [
                "body changes",
                "safe exercise",
                "nutrition balance",
                "emotional wellbeing"
            ],
            "tone": "encouraging, practical",
            "avoid": ["labor emergencies"],
            "insight_intent": "confidence and balance"
        }

    else:
        return {
            "mode": "pregnancy",
            "phase": "third trimester",
            "focus": [
                "delivery preparation",
                "sleep issues",
                "self-care",
                "warning signs"
            ],
            "tone": "calm, confident, preparedness-focused",
            "avoid": [],
            "insight_intent": "comfort and preparation"
        }
    
def postpartum_insights_by_day(
    day: int,
    delivery_type: str,
) -> dict:

    delivery_label = (
        "vaginal delivery recovery"
        if delivery_type == "vaginal"
        else "cesarean recovery"
    )

    if 1 <= day <= 14:
        return {
            "mode": "postpartum",
            "phase": "early postpartum",
            "focus": [
                "physical recovery",
                delivery_label,
                "emotional adjustment",
                "basic newborn care",
                "rest and self-care",
            ],
            "tone": "gentle, supportive, reassuring",
            "avoid": ["pregnancy", "labor"],
            "insight_intent": "comfort and reassurance",
        }

    return {
        "mode": "postpartum",
        "phase": "late postpartum",
        "focus": [
            "healing progress",
            "bonding with baby",
            "managing fatigue",
            "returning to daily routine",
            "asking for support",
        ],
        "tone": "encouraging, practical",
        "avoid": ["pregnancy", "labor"],
        "insight_intent": "confidence and balance",
    }

