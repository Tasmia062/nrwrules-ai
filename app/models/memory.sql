

CREATE TABLE IF NOT EXISTS chat_memory (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id TEXT NOT NULL,
    memory_type TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_chat_memory_user_id
ON chat_memory (user_id);

CREATE INDEX IF NOT EXISTS idx_chat_memory_created_at
ON chat_memory (created_at DESC);

ALTER TABLE chat_memory
ADD COLUMN IF NOT EXISTS chat_id TEXT NOT NULL DEFAULT 'default';

CREATE INDEX IF NOT EXISTS idx_chat_memory_user_chat
ON chat_memory (user_id, chat_id, created_at DESC);