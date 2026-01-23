from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

MEMORY_LIMIT = 5


async def load_recent_memories(
    db: AsyncSession,
    user_id: str,
    chat_id: str,
    limit: int = MEMORY_LIMIT,
) -> str:
    """
    Load recent chat memories for a specific user + chat.
    Returns a single formatted string for prompt injection.
    """
    query = text("""
        SELECT content
        FROM chat_memory
        WHERE user_id = :user_id
        AND chat_id = :chat_id
        ORDER BY created_at DESC
        LIMIT :limit
    """)

    result = await db.execute(
        query,
        {"user_id": user_id, "chat_id": chat_id, "limit": limit},
    )

    rows = result.fetchall()
    rows = rows[::-1]  # Reverse to chronological order
    return "\n".join(row[0] for row in rows)


async def save_memory(
    db: AsyncSession,
    user_id: str,
    chat_id: str,
    content: str,
    memory_type: str = "conversation",
):
    query = text("""
        INSERT INTO chat_memory (user_id, chat_id, memory_type, content)
        VALUES (:user_id, :chat_id, :memory_type, :content)
    """)

    await db.execute(
        query,
        {
            "user_id": user_id,
            "chat_id": chat_id, 
            "memory_type": memory_type,
            "content": content,
        },
    )
    await db.commit()

async def count_today_messages(
    db: AsyncSession,
    user_id: str,
) -> int:
    """
    Counts how many messages a user has sent today.
    NOTE: Postgres-specific date logic.
    """
    query = text("""
        SELECT COUNT(*)
        FROM chat_memory
        WHERE user_id = :user_id
          AND created_at::date = CURRENT_DATE
    """)

    result = await db.execute(query, {"user_id": user_id})
    return result.scalar() or 0
