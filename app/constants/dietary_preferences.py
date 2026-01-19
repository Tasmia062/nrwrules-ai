from enum import Enum

class DietaryPreference(str, Enum):
    NO_RESTRICTION = "no_restriction"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    PESCATARIAN = "pescatarian"
    GLUTEN_FREE = "gluten_free"
    LACTOSE_FREE = "lactose_free"
    HALAL = "halal"
    KOSHER = "kosher"
    LOW_SODIUM = "low_sodium"
    GESTATIONAL_DIABETES_FRIENDLY = "gestational_diabetes_friendly"

    @classmethod
    def list_values(cls) -> list[str]:
        return [item.value for item in cls]
