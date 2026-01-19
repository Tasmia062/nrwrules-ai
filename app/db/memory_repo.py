from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

MEMORY_LIMIT = 5


async def load_recent_memories(
    db: AsyncSession,
    user_id: str,
) -> str:
    query = text("""
        SELECT content
        FROM chat_memory
        WHERE user_id = :user_id
        ORDER BY created_at DESC
        LIMIT :limit
    """)

    result = await db.execute(
        query,
        {"user_id": user_id, "limit": MEMORY_LIMIT},
    )

    rows = result.fetchall()
    return "\n".join(row[0] for row in rows)


async def save_memory(
    db: AsyncSession,
    user_id: str,
    content: str,
    memory_type: str = "conversation",
):
    query = text("""
        INSERT INTO chat_memory (user_id, memory_type, content)
        VALUES (:user_id, :memory_type, :content)
    """)

    await db.execute(
        query,
        {
            "user_id": user_id,
            "memory_type": memory_type,
            "content": content,
        },
    )
    await db.commit()

