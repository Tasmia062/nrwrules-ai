def emergency_response(emergency_number: str, language: str = "en",) -> str:
    if language == "de":
        return f"""
🚨🚨🚨 NOTFALL 🚨🚨🚨

DIES IST EIN MEDIZINISCHER NOTFALL.

RUFEN SIE **{emergency_number}** SOFORT AN.
WARTEN SIE NICHT.
NUTZEN SIE DIESEN CHAT NICHT.

GEHEN SIE JETZT IN DAS NÄCHSTE KRANKENHAUS.

Mamabot kann in Notfällen nicht helfen.
"""

    # Default: English
    return f"""
🚨🚨🚨 EMERGENCY 🚨🚨🚨

THIS IS A MEDICAL EMERGENCY.

CALL **{emergency_number}** IMMEDIATELY.
DO NOT WAIT.
DO NOT USE THIS CHAT.

Go to the nearest hospital NOW.

Mamabot cannot help in emergencies.
"""
