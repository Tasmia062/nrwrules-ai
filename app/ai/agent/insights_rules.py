def pregnancy_insights_by_week(week: int) -> dict:
    if 1 <= week <= 12:
        return {
            "trimester": "first",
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
            "trimester": "second",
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
            "trimester": "third",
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
    
def postpartum_insights_by_day(day: int) -> dict:
    if 1 <= day <= 14:
        return {
            "mode": "postpartum",
            "trimester": "early postpartum",
            "focus": [
                "physical recovery",
                "emotional adjustment",
                "infant care basics",
                "self-care tips"
            ],
            "tone": "gentle, supportive, reassuring",
            "avoid": ["pregnancy", "labor", "delivery"],
            "insight_intent": "comfort and reassurance"
        }
    else:
        return {
            "mode": "postpartum",
            "trimester": "late postpartum",
            "focus": [
                "bonding with baby",
                "managing sleep deprivation",
                "returning to routine",
                "seeking support"
            ],
            "tone": "encouraging, practical",   
            "avoid": ["pregnancy", "labor", "delivery"],
            "insight_intent": "confidence and balance"
        }    