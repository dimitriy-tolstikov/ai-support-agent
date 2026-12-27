-- H3 (security audit): RLS на orders и support_tickets по владельцу (app.user_id), как в 0003 для conversations.
-- orders.user_id — uuid NOT NULL (0001). У support_tickets колонки владельца не было — добавляем nullable
--   (legacy-строки без диалога остаются null и видны только служебному контексту), backfill из conversations.user_id.
--
-- Служебный пропуск (НЕ fail-open для веба): когда app.user_id не задан (NULL/'') — доступ разрешён.
--   Так работают только серверные пути без user_conn: pool() в process_webhook_event (webhooks.py, upsert orders
--   по user_id из события) и будущие фоновые обработчики. Веб-контекст всегда идёт через user_conn (db.py),
--   который ставит app.user_id явно (fallback на demo — отдельная находка M3, здесь не меняется),
--   поэтому пустого контекста у пользовательских запросов не бывает.
-- Seed (0004) и migrate.py выполняются суперпользователем postgres: RLS их не ограничивает (FORCE не включён).
BEGIN;

ALTER TABLE support_tickets ADD COLUMN IF NOT EXISTS user_id uuid;
UPDATE support_tickets t SET user_id = c.user_id
  FROM conversations c WHERE t.conversation_id = c.id AND t.user_id IS NULL;
CREATE INDEX IF NOT EXISTS idx_support_tickets_user ON support_tickets (user_id);

ALTER TABLE orders          ENABLE ROW LEVEL SECURITY;
ALTER TABLE support_tickets ENABLE ROW LEVEL SECURITY;

DROP POLICY IF EXISTS orders_owner ON orders;
CREATE POLICY orders_owner ON orders
    USING (
        nullif(current_setting('app.user_id', true), '') IS NULL
        OR user_id = nullif(current_setting('app.user_id', true), '')::uuid
    )
    WITH CHECK (
        nullif(current_setting('app.user_id', true), '') IS NULL
        OR user_id = nullif(current_setting('app.user_id', true), '')::uuid
    );

DROP POLICY IF EXISTS support_tickets_owner ON support_tickets;
CREATE POLICY support_tickets_owner ON support_tickets
    USING (
        nullif(current_setting('app.user_id', true), '') IS NULL
        OR user_id = nullif(current_setting('app.user_id', true), '')::uuid
    )
    WITH CHECK (
        nullif(current_setting('app.user_id', true), '') IS NULL
        OR user_id = nullif(current_setting('app.user_id', true), '')::uuid
    );

COMMIT;
