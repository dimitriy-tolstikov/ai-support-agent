-- откат 0005: снятие RLS с orders/support_tickets и колонки user_id у тикетов
BEGIN;
DROP POLICY IF EXISTS support_tickets_owner ON support_tickets;
DROP POLICY IF EXISTS orders_owner ON orders;
ALTER TABLE support_tickets DISABLE ROW LEVEL SECURITY;
ALTER TABLE orders DISABLE ROW LEVEL SECURITY;
DROP INDEX IF EXISTS idx_support_tickets_user;
ALTER TABLE support_tickets DROP COLUMN IF EXISTS user_id;
COMMIT;
