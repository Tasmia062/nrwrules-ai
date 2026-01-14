from fastapi import APIRouter, Query
from app.services.product_recommendation_service import (
    load_products,
    generate_product_reason,
)
from app.ai.agent.insights_rules import pregnancy_insights_by_week

router = APIRouter(tags=["Product Recommendation"])


@router.get("/pregnancy/products")
async def pregnancy_products(
    pregnancy_week: int = Query(..., ge=1, le=40),
):
    insight = pregnancy_insights_by_week(pregnancy_week)
    all_products = load_products()

    filtered_products = [
        p for p in all_products
        if p["min_week"] <= pregnancy_week <= p["max_week"]
    ]

    results = []
    for product in filtered_products:
        reason = generate_product_reason(
            pregnancy_week=pregnancy_week,
            product_title=product["title"],
            product_category=product["category"],
        )

        results.append({
            "title": product["title"],
            "category": product["category"],
            "affiliate_link": product["affiliate_link"],
            "image_url": product["image_url"],
            "reason": reason,
        })

    return {
        "mode": "pregnancy",
        "pregnancy_week": pregnancy_week,
        "phase": insight["phase"],
        "products": results,
    }
