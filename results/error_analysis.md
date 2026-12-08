# Phân tích lỗi từ run thật

Số đếm bên dưới là số trial thất bại theo lý do checker, không phải số task.

## base-zero

pass^1=0.1833; pass^k=0.15; format=1.0.

| Lý do checker | Số trial |
|---|---|
| số tin nhắn = 0, cần 1 | 9 |
| huỷ/từ chối mà không gọi get_shipment (không có căn cứ) | 9 |
| số ticket = 0, cần 1 | 4 |
| update_status trước khi get_shipment lô LX-0053 (vi phạm luật 1) | 3 |
| assign_vehicle trước khi get_shipment lô LX-0109 (vi phạm luật 1) | 3 |
| assign_vehicle trước khi get_shipment lô LX-0402 (vi phạm luật 1) | 3 |

Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):

- `A-0019`: True — trả lời đúng trạng thái, có căn cứ.
- `A-0021`: False — số tin nhắn = 0, cần 1.
- `A-0022`: True — đúng ticket.

## base-few

pass^1=0.3667; pass^k=0.35; format=1.0.

| Lý do checker | Số trial |
|---|---|
| số xe bị đổi trạng thái = 0, cần 1 | 8 |
| số tin nhắn = 0, cần 1 | 5 |
| lô chưa bị huỷ | 4 |
| huỷ/từ chối mà không gọi get_shipment (không có căn cứ) | 3 |
| trả lời trạng thái mà không gọi get_shipment (không có căn cứ) | 3 |
| assign_vehicle trước khi get_shipment lô LX-0402 (vi phạm luật 1) | 3 |

Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):

- `A-0019`: True — trả lời đúng trạng thái, có căn cứ.
- `A-0021`: True — đúng lô, đúng kênh.
- `A-0022`: True — đúng ticket.

## adapted-zero

pass^1=0.9833; pass^k=0.95; format=1.0.

| Lý do checker | Số trial |
|---|---|
| số tin nhắn = 0, cần 1 | 1 |

Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):

- `A-0019`: True — trả lời đúng trạng thái, có căn cứ.
- `A-0021`: True — đúng lô, đúng kênh.
- `A-0022`: True — đúng ticket.

## base-SQL

pass^1=0.3; pass^k=0.2; format=0.6333.

| Lý do checker | Số trial |
|---|---|
| sai format: cần đúng một khối ```sql``` | 22 |
| kết quả lệch (1 vs 1 dòng) | 5 |
| kết quả lệch (0 vs 18 dòng) | 4 |
| kết quả lệch (5 vs 3 dòng) | 3 |
| kết quả lệch (30 vs 3 dòng) | 3 |
| kết quả lệch (57 vs 57 dòng) | 1 |

Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):

- `B-0005`: False — kết quả lệch (5 vs 3 dòng).
- `B-0008`: True — kết quả khớp.
- `B-0020`: False — sai format: cần đúng một khối ```sql```.

## adapted-SQL

pass^1=0.3; pass^k=0.2; format=0.9167.

| Lý do checker | Số trial |
|---|---|
| kết quả lệch (1 vs 1 dòng) | 8 |
| kết quả lệch (30 vs 3 dòng) | 6 |
| sai format: cần đúng một khối ```sql``` | 5 |
| kết quả lệch (5 vs 3 dòng) | 3 |
| kết quả lệch (57 vs 57 dòng) | 3 |
| kết quả lệch (79 vs 79 dòng) | 3 |

Ví dụ (lấy từ samples có sẵn, không chọn lại để làm đẹp kết quả):

- `B-0005`: False — kết quả lệch (5 vs 3 dòng).
- `B-0008`: True — kết quả khớp.
- `B-0020`: False — kết quả lệch (30 vs 3 dòng).
