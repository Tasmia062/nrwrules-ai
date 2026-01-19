from pydantic import BaseModel, Field
from typing import List, Dict

# -----------------------
# Weekly Food Plan Schemas
# -----------------------
class FoodItemResponse(BaseModel):
    name: str = Field(..., description="Food name")
    nutrients: List[str] = Field(..., description="List of 1–2 key nutrients, e.g., ['High in iron']")
    benefits: List[str] = Field(..., description="List of 1–2 pregnancy-safe benefits")

class DailyFoodPlan(BaseModel):
    day: int = Field(..., ge=1, le=7, description="Day number 1–7")
    items: List[FoodItemResponse] = Field(..., min_items=5, max_items=5, description="List of 5 food items for the day")

class WeeklyFoodPlanResponse(BaseModel):
    week: int = Field(..., description="Pregnancy week number")
    daily_plan: List[DailyFoodPlan] = Field(..., description="7-day plan with 5 items per day")


# -----------------------
# Recipe Schemas
# -----------------------
class RecipeResponse(BaseModel):
    title: str = Field(..., description="Recipe title")
    description: str = Field(..., description="Short description of recipe")

class FoodRecipeResponse(BaseModel):
    food_item: str = Field(..., description="Food item for which recipes are generated")
    recipes: List[RecipeResponse] = Field(..., min_items=2, max_items=3, description="List of 2–3 recipes")


# -----------------------
# Meal Plan Schemas
# -----------------------
class MealPlanResponse(BaseModel):
    food_item: str = Field(..., description="Food item for meal plan")
    meal_plan: Dict[str, str] = Field(..., description="Full meal plan with keys: breakfast, lunch, dinner, snack")


class WeeklyFoodListResponse(BaseModel):
    pregnancy_week: int = Field(..., description="Pregnancy week number")
    dietary_preference: str = Field(..., description="Dietary preference")
    foods: List[str] = Field(..., min_items=15, max_items=25)