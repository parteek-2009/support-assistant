-- Stop the history writer before rolling back to the one-question app.
DO $rollback$
BEGIN
    SET LOCAL lock_timeout = '3s';
    LOCK TABLE public.conversations, public.messages IN ACCESS EXCLUSIVE MODE;

    IF EXISTS (SELECT 1 FROM public.messages WHERE turn_number <> 1) THEN
        RAISE EXCEPTION 'Rollback would lose follow-up order';
    END IF;
    IF EXISTS (SELECT 1 FROM public.conversations WHERE solved) THEN
        RAISE EXCEPTION 'Rollback would lose a solved status';
    END IF;

    ALTER TABLE public.messages DROP COLUMN turn_number;
    ALTER TABLE public.conversations DROP COLUMN solved;
END
$rollback$;
