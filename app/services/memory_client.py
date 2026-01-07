from pymongo import MongoClient
from app.core.config import settings


client = MongoClient(settings.MONGODB_URI)
db = client[settings.MONGODB_DB]




def get_semantic_memory(user_id: str):
    record = db.semantic.find_one({"user_id": user_id})
    return record or {}




def get_procedural_memory():
    record = db.procedural.find_one({"type": "procedural"})
    return record or {}




def save_semantic_memory(user_id: str, data: dict):
    db.semantic.update_one(
        {"user_id": user_id},
        {"$set": data},
        upsert=True
    )
