-- Q01
SELECT e.unit_id FROM scope e
LEFT JOIN ledger l USING (order_id, source_seq)
-- Thiếu dòng ledger cũng là vi phạm: chưa đối chứng được thì chưa đạt.
WHERE l.amount_vnd IS NULL OR e.amount_vnd IS DISTINCT FROM l.amount_vnd
-- Q02
SELECT e.unit_id FROM scope e
LEFT JOIN status_snapshot s USING (order_id, cutoff_utc)
-- Snapshot ở cutoff khác không ghép được, nên s.status là NULL.
WHERE s.status IS NULL OR e.status IS DISTINCT FROM s.status
-- Q03
SELECT unit_id FROM scope
-- trim mặc định chỉ bỏ dấu cách, nên dùng regex cho mọi ký tự trắng.
WHERE customer_id IS NULL OR regexp_full_match(customer_id, '[\s\x0b\p{Z}]*')
-- Q04
SELECT unit_id FROM scope
WHERE amount_is_integer IS NOT TRUE
   OR amount_vnd IS NULL OR amount_vnd < 0
   OR status IS NULL OR status NOT IN ('pending', 'paid', 'cancelled', 'refunded')
-- Q05
SELECT unit_id FROM scope
GROUP BY order_id, source_seq, unit_id
HAVING count(*) > 1
-- Q06
SELECT unit_id FROM scope
-- Hợp lệ trong đoạn [0 s, 300 s] kể từ lúc phát sinh.
WHERE ingest_ts < event_at OR ingest_ts > event_at + INTERVAL 300 SECOND
