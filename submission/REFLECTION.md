# Phản tư kỹ thuật

| Nội dung | Ghi nhận |
|---|---|
| Một quyết định kỹ thuật đã đổi sau phép kiểm. Ghi tên phép kiểm và thay đổi. | Q03 dùng `regexp_full_match` thay cho cách kiểm chuỗi trắng bằng `trim`. Phép kiểm công khai `test_diagnostic_bad_ids_and_denominators[Q03]` chỉ có NULL và chuỗi dấu cách; phép thử bổ sung cho thấy `trim` mặc định bỏ sót chuỗi chỉ có tab hoặc xuống dòng, còn regex bắt được. Đây là lựa chọn được xác nhận bằng phép thử, không phải sửa sau một test công khai bị lỗi. |
| Một giới hạn còn lại và tình huống ảnh hưởng đến kết quả. | Detector PII dựa trên regex nên bỏ sót định dạng ngoài `docs/POLICY.md`, ví dụ `(0909) 123 456`, cũng như tên và địa chỉ; nếu chúng nằm trong `delivery_note` thì agent vẫn đọc được. |
| Mức dùng AI theo RULES, công cụ và phần đã dùng nếu có, cùng cách tự kiểm. |tôi viết mã CP1–CP5, workflow, nhãn hợp đồng REPORT, REFLECTION dựa trên gợi ý; . Kiểm bằng `run.py check CP1`–`CP5` đạt, `run.py test` 88 passed (26 stretch skipped), `evaluate.py` điểm D công khai 85/85. |
