-- Keep the current one-question writer working until the new app is deployed.
DO $migration$
BEGIN
    SET LOCAL lock_timeout = '3s';
    LOCK TABLE public.conversations, public.messages IN ACCESS EXCLUSIVE MODE;

    -- Only a single pair can safely be assigned turn 1 without guessing.
    IF EXISTS (
        SELECT 1 FROM public.messages
        GROUP BY conversation_id
        HAVING count(*) <> 2
            OR count(*) FILTER (WHERE role = 'customer') <> 1
            OR count(*) FILTER (WHERE role = 'assistant') <> 1
    ) THEN
        RAISE EXCEPTION 'Expected one customer and one assistant message per existing thread';
    END IF;

    ALTER TABLE public.conversations ADD COLUMN solved boolean NOT NULL DEFAULT false;
    ALTER TABLE public.messages
        ADD COLUMN turn_number integer NOT NULL DEFAULT 1 CHECK (turn_number > 0),
        ADD CONSTRAINT messages_turn_role_key UNIQUE (conversation_id, turn_number, role);
END
$migration$;
