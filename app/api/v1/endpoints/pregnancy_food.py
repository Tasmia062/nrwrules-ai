from fastapi import APIRouter, Query
from typing import List

from app.schemas.pregnancy_food_schema import (
    WeeklyFoodPlanResponse,
    FoodRecipeResponse,
    MealPlanResponse,
)
from app.services.pregnancy_food_service import (
    generate_weekly_food_plan,
    generate_food_recipes,
    generate_meal_plan,
)
from app.constants.dietary_preferences import DietaryPreference
from app.schemas.pregnancy_food_schema import WeeklyFoodListResponse
from app.services.pregnancy_food_service import generate_weekly_food_list

router = APIRouter(tags=["Pregnancy Food Recommendations"])

# -----------------------
# Weekly Food List Route
# -----------------------
@router.get(
    "/pregnancy/food/list",
    response_model=WeeklyFoodListResponse,
)
async def weekly_food_list(
    pregnancy_week: int = Query(..., ge=1, le=40, description="Pregnancy week number"),
    dietary_preference: DietaryPreference = Query(
        DietaryPreference.VEGETARIAN,
        description="Dietary preference",
    ),
):
    """
    Returns a pregnancy-safe food list for the given week.
    Food names only.
    """
    return generate_weekly_food_list(
        pregnancy_week=pregnancy_week,
        dietary_preference=dietary_preference,
    )

# -----------------------
# Weekly Food Plan Route
# -----------------------
@router.get("/pregnancy/food/weekly", response_model=WeeklyFoodPlanResponse)
async def weekly_food_plan(
    user_id: str = Query(..., description="User ID"),
    pregnancy_week: int = Query(..., ge=1, le=40, description="Pregnancy week number"),
    dietary_preference: DietaryPreference = Query(DietaryPreference.VEGETARIAN, description="Dietary preference",),
    food_items: List[str] = Query(
        ...,
        description="Allowed food items (repeat query param)",
    ),
):
    """
    Returns a deterministic 7-day pregnancy food plan (5 items/day) 
    based on user diet and allowed food items.
    """
    return generate_weekly_food_plan(
        user_id=user_id,
        pregnancy_week=pregnancy_week,
        dietary_preference=dietary_preference,
        food_items=food_items,
    )


# -----------------------
# Food Recipes Route
# -----------------------
@router.get("/pregnancy/food/recipes", response_model=FoodRecipeResponse)
async def food_recipes(
    user_id: str = Query(..., description="User ID"),
    food_item: str = Query(..., description="Food item to generate recipes for"),
    dietary_preference: DietaryPreference = Query(DietaryPreference.VEGETARIAN,),
):
    """
    Returns 2–3 pregnancy-safe recipes for a given food item.
    """
    return generate_food_recipes(
        user_id=user_id,
        food_item=food_item,
        dietary_preference=dietary_preference,
    )


# -----------------------
# Full Meal Plan Route
# -----------------------
@router.get("/pregnancy/food/meal-plan", response_model=MealPlanResponse)
async def meal_plan(
    user_id: str = Query(..., description="User ID"),
    food_item: str = Query(..., description="Food item to generate meal plan for"),
    dietary_preference: DietaryPreference = Query(DietaryPreference.VEGETARIAN,),
):
    """
    Returns a one-day pregnancy-safe meal plan for a given food item 
    (breakfast, lunch, dinner, snack).
    """
    return generate_meal_plan(
        user_id=user_id,
        food_item=food_item,
        dietary_preference=dietary_preference,
    )
