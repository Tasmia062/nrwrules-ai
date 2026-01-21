from typing import List, Optional
from app.services.azure_client import generate_with_azure
from app.ai.safety.food_output_guard import validate_food_response
from app.constants.dietary_preferences import DietaryPreference
from app.schemas.pregnancy_food_schema import (
    WeeklyFoodPlanResponse,
    FoodRecipeResponse,
    MealPlanResponse,
    WeeklyFoodListResponse,
)

def get_nutrient_focus_by_week(pregnancy_week: int) -> list[str]:
    """
    Returns nutrient focus areas based on pregnancy week.
    Informational only – no medical advice.
    """
    if 1 <= pregnancy_week <= 12:
        return ["Folate", "Iron"]
    elif 13 <= pregnancy_week <= 20:
        return ["Calcium", "Protein"]
    elif 21 <= pregnancy_week <= 28:
        return ["Iron", "Omega-3 (DHA)"]
    elif 29 <= pregnancy_week <= 36:
        return ["Calcium", "Magnesium"]
    elif 37 <= pregnancy_week <= 40:
        return ["Protein", "Omega-3 (DHA)"]
    else:
        return []


# -------------------
# Weekly Food List
# -------------------
def generate_weekly_food_list(
    pregnancy_week: int,
    dietary_preference: DietaryPreference,
) -> WeeklyFoodListResponse:
    """
    Generates a food list for a given week.
    Food names only. Deterministic output.
    """

    # Nutrient focus (informational only)
    nutrient_focus_map = {
        range(1, 13): ["Folate", "Iron"],
        range(13, 21): ["Calcium", "Protein"],
        range(21, 29): ["Iron", "Omega-3 (DHA)"],
        range(29, 37): ["Calcium", "Magnesium"],
        range(37, 41): ["Protein", "Omega-3 (DHA)"],
    }

    nutrient_focus = []
    for r, nutrients in nutrient_focus_map.items():
        if pregnancy_week in r:
            nutrient_focus = nutrients
            break

    nutrient_focus_text = ", ".join(nutrient_focus) if nutrient_focus else "general pregnancy nutrition"

    prompt = f"""
Generate a list of food items (ingredients).

Pregnancy week: {pregnancy_week}
Dietary preference: {dietary_preference.value}
Primary nutrient focus: {nutrient_focus_text}

Rules:
- Food names only (no descriptions)
- Prioritize foods rich in the nutrient focus
- No supplements, powders, or raw items
- Avoid medical claims
- Output JSON only

OUTPUT FORMAT:
{{
  "pregnancy_week": {pregnancy_week},
  "dietary_preference": "{dietary_preference.value}",
  "foods": ["Food name 1","Food name 2", "..."]
}}
"""

    # Generate from Azure LLM
    raw_response = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate food list"}]
    )

    # Validate AI response
    validated = validate_food_response(raw_response, route_type="food_list")
    if not validated:
        raise ValueError("Food list generation failed validation")

    MAX_FOODS = 25
    validated["foods"] = validated["foods"][:MAX_FOODS]
    # Use parse_obj since validated is already a dict
    return WeeklyFoodListResponse.parse_obj(validated)


# -------------------
# Weekly Food Plan
# -------------------
def generate_weekly_food_plan(
    user_id: str,
    pregnancy_week: int,
    dietary_preference: DietaryPreference,
    food_items: Optional[List[str]] = None,
) -> WeeklyFoodPlanResponse:
    """
    Generates a deterministic 7-day pregnancy food plan (5 items per day) using LLM.
    """
    if not food_items:
        food_items = generate_weekly_food_list(
            pregnancy_week, dietary_preference
        ).foods

    nutrient_focus = get_nutrient_focus_by_week(pregnancy_week)
    nutrient_focus_text = ", ".join(nutrient_focus) if nutrient_focus else "general pregnancy nutrition"

    food_list_text = "\n".join(
        f"{idx + 1}. {name}" for idx, name in enumerate(food_items)
    )
    prompt = f"""
You MUST generate a deterministic 7-day pregnancy food plan using ONLY the following food items.

User: {user_id}
Pregnancy week: {pregnancy_week}
Dietary preference: {dietary_preference.value}
Nutrient focus for this week: {nutrient_focus_text}

Allowed food items:
{food_list_text}

Instructions:
- Use ONLY the provided food items
- Assign exactly 5 items per day
- Repeat items if needed
- When listing nutrients and benefits, PRIORITIZE the nutrient focus above
- Provide nutrients (1-2 per item) and benefits (1-2 per item)
- Use neutral, informational language like "supports" or "helps maintain"
- Output JSON only

OUTPUT FORMAT:
{{
  "week": {pregnancy_week},
  "daily_plan": [
    {{
      "day": 1,
      "items": [
        {{
          "name": "Food name 1",
          "nutrients": ["..."],
          "benefits": ["..."]
        }}
      ]
    }}
  ]
}}
"""
    raw_response = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate weekly food plan"}]
    )
    validated = validate_food_response(raw_response, route_type="weekly")
    if not validated:
        raise ValueError("AI response failed validation.")
    return WeeklyFoodPlanResponse.parse_obj(validated)

# -------------------
# Recipe Generation
# -------------------
def generate_food_recipes(user_id: str, food_item: str, dietary_preference: DietaryPreference) -> FoodRecipeResponse:
    """
    Generates 2–3 pregnancy-safe recipes for a single food item.
    Returns pregnancy safe recipes.
    """
    prompt = f"""
Generate 2-3 pregnancy-safe recipes for food item below.

User: {user_id}
Food Item: {food_item}
Dietary preference: {dietary_preference.value}

Instructions:
- Use only the provided food item
- Recipes must be fully cooked and pregnancy-safe
- Do not provide medical claims, calories, or dosage
- Output JSON only

OUTPUT FORMAT:
{{
  "food_item": "{food_item}",
  "recipes": [
    {{
      "title": "...",
      "description": "..."
    }}
  ]
}}
"""
    raw_response = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate food recipes"}]
    )
    validated = validate_food_response(raw_response, route_type="recipes")
    if not validated:
        raise ValueError("AI response failed validation.")
    return FoodRecipeResponse.parse_obj(validated)

# -------------------
# Full Meal Plan
# -------------------
def generate_meal_plan(user_id: str, food_item: str, dietary_preference: DietaryPreference) -> MealPlanResponse:
    """
    Generates a full meal plan (breakfast, lunch, dinner, snack) for a single food item.
    Returns a MealPlanResponse Pydantic model.
    """
    prompt = f"""
Create a one-day pregnancy-safe meal plan for the food item.

User: {user_id}
Food Item: {food_item}
Dietary preference: {dietary_preference.value}

Instructions:
- Provide meal suggestions for breakfast, lunch, dinner, and snack
- Meals must be fully cooked and pregnancy-safe
- Do not provide medical claims, calories, or dosage
- Use only informational language
- Output JSON only

OUTPUT FORMAT:
{{
  "food_item": "{food_item}",
  "meal_plan": {{
    "breakfast": "...",
    "lunch": "...",
    "dinner": "...",
    "snack": "..."
  }}
}}
"""
    raw_response = generate_with_azure(
        prompt,
        user_content_list=[{"type": "text", "text": "Generate meal plan"}]
    )
    validated = validate_food_response(raw_response, route_type="meal_plan")
    if not validated:
        raise ValueError("AI response failed validation.")
    return MealPlanResponse.parse_obj(validated)
