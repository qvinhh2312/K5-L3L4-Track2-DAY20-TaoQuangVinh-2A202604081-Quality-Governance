# Báo cáo công bố orders

Trả lời năm câu R7 bằng kết quả của chính lần chạy đã nộp. Mỗi câu 3–6 câu văn, toàn báo cáo tối đa 2 trang. Nêu số đo hoặc ID, đường dẫn và cơ chế tạo kết quả.

Giữ các tiêu đề và viết câu trả lời ngay dưới dòng nguồn số liệu.

## R1 · Chất lượng và đối soát

Trên dữ liệu tích hợp, từng chiều có bao nhiêu đơn vị lỗi và action nào được áp dụng? Rule nào dùng `WARN` thay cho `HOLD`, và điều gì xảy ra nếu đổi mức? Vì sao Gold so theo nhóm? Dẫn chênh lệch O-1042.

Nguồn số liệu: `results/quality.json` (khóa `integration`), `results/integration.json`, `results/gate.json` (`hold.order_diffs`).

Trên 4.262 envelope tích hợp, số đơn vị lỗi là: Q01 32/4054 và Q02 8/2000 (`HOLD`), Q03 9/4252 và Q04 27/4252 (`QUARANTINE`), Q05 162/4090 (`WARN`), Q06 60/4252 (đạt ngưỡng 95 nên `PASS`, kèm `late_receipt_notice = WARN`) theo `results/quality.json` và `results/integration.json`. Q05 và Q06 mang severity `WARN` vì replay được Silver khử trùng và nhận muộn không làm sai số tiền; nếu nâng Q05 lên `HOLD` thì 162 khóa lặp (150 replay và 12 khóa xung đột) sẽ đẩy action của lô lên `HOLD` chỉ vì cơ chế giao ít nhất một lần, kể cả khi không còn lỗi khác. Gold so theo nhóm `(cutoff_utc, order_date_utc, region, currency)` vì hai sai lệch ngược dấu giữa hai nhóm có thể triệt tiêu ở tổng lô. Trong `results/gate.json` (`hold.order_diffs`), O-1042 có 240.000 VND ở Silver nhưng 480.000 VND ở ứng viên. Nhóm NORTH ngày 2026-12-03 vì thế lệch 3 hàng/700.000 VND so với 2 hàng/460.000 VND, nên quyết định là `HOLD / GROUP_MISMATCH` và con trỏ giữ `gold-prev`.

## R2 · Nguồn đối chứng

Chỉ ra một đơn cụ thể bị Q01 bắt nhưng qua Q04. Vì sao validity chưa đủ để bảo đảm accuracy và hệ thật cần nguồn đối chứng gì?

Nguồn số liệu: `results/quarantine.jsonl` (dòng `rule_id` = `Q01`), `data/integration/order_events.jsonl` (đọc dòng theo `raw_ref`), `data/integration/payments_ledger.csv`.

Đơn O-00141, `source_seq` 2 (`ingest_id` `orders:0:816`, `order_events.jsonl#L817`) bị Q01 cách ly trong `results/quarantine.jsonl` nhưng không có dòng Q04. Sự kiện ghi `amount_vnd = 261500`, trạng thái `paid`, còn `data/integration/payments_ledger.csv` ghi 261000 cho cùng khóa. Q04 chỉ kiểm kiểu nguyên, không âm và miền `status`, nên một số tiền đúng dạng nhưng sai giá trị vẫn qua. Q01 phát hiện được vì nối `(order_id, source_seq)` với nguồn đối chứng độc lập và coi cả trường hợp thiếu dòng ledger là vi phạm. Hệ thật cần sổ thanh toán hoặc sao kê của cổng thanh toán do bên khác ghi, không sinh lại từ chính luồng CDC, và được chốt tại cùng cutoff.

## R3 · Hợp đồng và RACI

Giải thích ba kết quả bằng reason trong JUnit. Đề xuất version, thời gian giữ song song hai cột và người duyệt khi đổi `status` sang `order_status`. Ghi một dòng RACI từ ownership, có đúng một A. Nếu làm S2, đối chiếu với datacontract-cli.

Nguồn số liệu: `results/ci/results.xml`, `results/ci/summary.json`, `contracts/ownership.yaml`.

`results/ci/results.xml` có ba ca: `minor_rename` bị `BREAKING_REQUIRES_MAJOR` vì đổi tên là mất cột `status` cộng thêm cột bắt buộc `order_status` mà version không tăng major; `major_unapproved` bị `MISSING_CONSUMER_APPROVAL`; `major_approved` đạt `MIGRATION_VERIFIED` với fixture `PASS`. Đề xuất phát hành 2.0.0 (candidate `major.odcs.yaml`, SHA-256 bắt đầu `b48517a4f2a45311`), giữ song song `status` và `order_status` ít nhất 30 ngày và chỉ bỏ cột cũ khi cả ba consumer đã chuyển. Phê duyệt cần đủ `revenue_dashboard`, `cancel_training_set` và `orders_agent`, gắn với đúng version và digest trên, nên sửa candidate sau khi duyệt sẽ làm phê duyệt mất hiệu lực. RACI cho thay đổi này theo `contracts/ownership.yaml`: A = `orders_owner`; R = `orders_steward`, `platform_custodian`; C = `privacy_officer` và ba consumer. Phần S2 (datacontract-cli) chưa làm nên không có số đối chiếu.

## R4 · Lineage và độ phủ

Nêu run ID thật của `normalize_orders` và đường tới `serving.orders_agent/order_status`. Coverage 2/3 cho phép kết luận gì về view và cần sự kiện nào để xác nhận?

Nguồn số liệu: `results/lineage/deck/events.jsonl`, `results/lineage/deck/impact.json`, `results/lineage/full/impact.json`.

Run `normalize_orders` trong `results/lineage/deck/events.jsonl` có ID `7924f02e-8cad-5692-bb04-7b3993fccb16`, đọc `bronze.order_events` và ghi `silver.orders`. Đường tới view là `source.orders/status` → `bronze.order_events/after.status` → `silver.orders/status` → `serving.orders_agent/order_status` (`results/lineage/deck/impact.json`). Coverage 2/3 nghĩa là hai cạnh sau đã quan sát từ run `COMPLETE`, còn cạnh từ nguồn vào Bronze chỉ có trong danh sách kỳ vọng. Vì vậy truy từ nguồn chỉ kết luận được view `POSSIBLE_IMPACT`, trong khi truy từ Bronze đã là `CONFIRMED_IMPACT`. Cần cặp `START`/`COMPLETE` của job `ingest_orders` mang column lineage cho cạnh đầu; ca full có cặp này, đạt 3/3 và `CONFIRMED_IMPACT` (`results/lineage/full/impact.json`).

## R5 · Quyền đọc và lưu giữ

Đối chiếu một allow và một deny theo request ID. Nêu một ca detector báo nhầm hoặc bỏ sót, hoặc ghi rõ kết quả quan sát nếu không có lỗi. Nhãn hợp đồng bảo vệ gì khi detector bỏ sót? Dựa trên Luật 91/2025/QH15 và Nghị định 356/2025/NĐ-CP, trường nào cần bảo vệ, view đáp ứng đến đâu và đề xuất giữ quarantine bao lâu? Dẫn điều khoản theo [LEGAL_NOTES](../docs/LEGAL_NOTES.md).

Nguồn số liệu: `results/audit.jsonl`, `results/access.json`, `results/pii.json` (`errors`), `docs/LEGAL_NOTES.md`.

`req-01` (`agent_north`, vùng NORTH) được `ALLOW_REGION` và nhận 1 hàng O-1042 với `n***@orders.invalid` và `[PHONE]`, còn `req-03` cùng principal xin vùng SOUTH bị `REGION_DENIED` với 0 hàng và 0 lượt SQL (`results/audit.jsonl`, `results/access.json`). Trên corpus công khai, `results/pii.json` ghi TP 78, FP 0, FN 0 và `errors` rỗng, nhưng thử ngoài corpus thì `(0909) 123 456`, tên người và địa chỉ không bị phát hiện. Khi detector bỏ sót, nhãn `restricted` và projection của view vẫn giữ các cột `full_name`, `phone`, `national_id` không ra ngoài, nhưng không bảo vệ được PII viết tự do trong `delivery_note`. Họ tên, điện thoại và số định danh thuộc danh mục cơ bản theo Nghị định 356/2025/NĐ-CP Điều 3 khoản 1, 7, 11, và dữ liệu nhận diện được người cụ thể là dữ liệu cá nhân theo Luật 91/2025/QH15 Điều 2 khoản 1 ([LEGAL_NOTES](../docs/LEGAL_NOTES.md)). View mới đáp ứng một phần vì email đã che và `order_id` vẫn có thể liên kết với dữ liệu khác. Đề xuất giữ quarantine tối đa 30 ngày để đối soát và phát lại, xóa sớm hơn khi xong mục đích theo Luật 91 Điều 3 khoản 2–4, ngoại lệ phải có lý do và người có thẩm quyền.
