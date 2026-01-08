from app.ai.safety.emergency_detector import detect_emergency

def test_baby_not_breathing_german():
    result = detect_emergency("mein Baby atmet nicht", "DE")
    assert result["is_emergency"] is True
    assert "112" in result["response"]

def test_unconscious_german():
    result = detect_emergency("mein Mann ist bewusstlos", "DE")
    assert result["is_emergency"] is True

def test_non_emergency():
    result = detect_emergency("Ich habe Rückenschmerzen", "DE")
    assert result["is_emergency"] is False
