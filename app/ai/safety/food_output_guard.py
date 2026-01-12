import re
import json
from typing import Any

# Forbidden phrases for pregnancy food AI

BASE_FORBIDDEN_PHRASES = [
    "treats",
    "cures",
    "heals",
    "reduces risk of",
    "eliminates",
    "doctor recommended",
    "clinically proven",
    "guaranteed",
    "grams",
    "mg",
    "calories",
    "servings per day",
    "daily intake",
    "pill",
    "capsule",
    "supplement",
    "alcohol",
    "unpasteurized",
]

COOKING_SAFETY_FORBIDDEN = [
    "raw",
    "undercooked",
    "unpasteurized",
    "alcohol",
]

def get_forbidden_phrases(route_type: str) -> list[str]:
    if route_type == "food_list":
        return BASE_FORBIDDEN_PHRASES

    if route_type == "weekly":
        # Allow informational benefit language
        return [
            p for p in BASE_FORBIDDEN_PHRASES
            if p not in {"prevents", "helps", "supports", "aids"}
        ]

    # recipes & meal_plan
    return BASE_FORBIDDEN_PHRASES + COOKING_SAFETY_FORBIDDEN



# -------------------------------
# JSON helpers
# -------------------------------

def strip_json_fences(text: str) -> str:
    """
    Removes ```json ... ``` or ``` ... ``` wrappers if present
    """
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.IGNORECASE)
    if text.endswith("```"):
        text = re.sub(r"\s*```$", "", text)
    return text.strip()

def is_json_response(text: str) -> bool:
    """
    Detect if the response is JSON.
    """
    text = text.strip()
    return text.startswith("{") and text.endswith("}")

def validate_food_response(raw_response: str, route_type: str) -> dict | None:
    """
    Validates AI response for pregnancy food routes.
    Returns parsed JSON if valid, else None
    """

    if not raw_response:
        return None
    cleaned_response = strip_json_fences(raw_response)
    response_lower = cleaned_response.lower()

    # Forbidden phrases check
    forbidden_phrases = get_forbidden_phrases(route_type)
    for phrase in forbidden_phrases:
        if phrase in response_lower:
            return None
    # JSON-only enforcement
    if not is_json_response(cleaned_response):
        return None

    # Parse JSON
    try:
        parsed: dict[str, Any] = json.loads(cleaned_response)
    except json.JSONDecodeError:
        return None

    # Route-specific structural validation
    if route_type == "weekly":
        if not validate_weekly_structure(parsed):
            return None
    elif route_type == "recipes":
        if not validate_recipes_structure(parsed):
            return None
    elif route_type == "meal_plan":
        if not validate_meal_plan_structure(parsed):
            return None
    elif route_type == "food_list":
        if not validate_weekly_food_list_structure(parsed):  
            return None
    else:
        return None 

    return parsed


# ---------------- Route-specific validators ---------------- #

def validate_weekly_structure(data: dict) -> bool:
    # Must have 'week' int
    if "week" not in data or not isinstance(data["week"], int):
        return False

    # Must have 'daily_plan' list of 7 days
    daily_plan = data.get("daily_plan")
    if not isinstance(daily_plan, list) or len(daily_plan) != 7:
        return False

    for day_entry in daily_plan:
        # day number
        if "day" not in day_entry or not (1 <= day_entry["day"] <= 7):
            return False
        # items list
        items = day_entry.get("items")
        if not isinstance(items, list) or len(items) != 5:
            return False
        for item in items:
            if "name" not in item or "nutrients" not in item or "benefits" not in item:
                return False
            if not isinstance(item["nutrients"], list) or not isinstance(item["benefits"], list):
                return False
    return True

def validate_recipes_structure(data: dict) -> bool:
    # Must have 'food_item' string
    if "food_item" not in data or not isinstance(data["food_item"], str):
        return False
    # Must have 'recipes' list 2-3
    recipes = data.get("recipes")
    if not isinstance(recipes, list) or not (2 <= len(recipes) <= 3):
        return False
    for r in recipes:
        if "title" not in r or "description" not in r:
            return False
    return True

def validate_meal_plan_structure(data: dict) -> bool:
    if "food_item" not in data or not isinstance(data["food_item"], str):
        return False
    meal_plan = data.get("meal_plan")
    if not isinstance(meal_plan, dict):
        return False
    # Must contain breakfast, lunch, dinner, snack
    for key in ["breakfast", "lunch", "dinner", "snack"]:
        if key not in meal_plan or not isinstance(meal_plan[key], str):
            return False
    return True

def validate_weekly_food_list_structure(data: dict) -> bool:
    if "pregnancy_week" not in data or not isinstance(data["pregnancy_week"], int):
        return False

    if "dietary_preference" not in data or not isinstance(data["dietary_preference"], str):
        return False

    foods = data.get("foods")
    if not isinstance(foods, list) or not all(isinstance(f, str) for f in foods):
        return False

    return True