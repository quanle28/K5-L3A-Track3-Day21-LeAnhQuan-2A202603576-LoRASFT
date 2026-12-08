# Mask audit · A-0002 · decision 3/4

Người dùng: Lo lx-0260 bi tre, doi sang xe khac phu hop giup toi.

## Phần được tính loss (37 / 1194 token)

```text
<tool_call>
{"name": "assign_vehicle", "arguments": {"shipment_id": "LX-0260", "vehicle_id": "XL-89"}}
</tool_call><|im_end|>
```

## Phần bị loại khỏi loss (trích)

```text
"customer_id": "C-002", "origin_hub": "CT1", "dest_city": "Cần Thơ", "status": "in_transit", "cold_chain": 0, "weight_kg": 1800, "promised_date": "2027-03-13", "vehicle_id": "XL-90"}
</tool_response><|im_end|>
<|im_start|>assistant
<tool_call>
{"name": "find_vehicles", "arguments": {"hub": "CT1", "vehicle_type": "truck", "min_capacity_kg": 1800}}
</tool_call><|im_end|>
<|im_start|>user
<tool_response>
[{"vehicle_id": "XL-89", "type": "truck", "capacity_kg": 3000}, {"vehicle_id": "XL-87", "type": "truck", "capacity_kg": 5000}]
</tool_response><|im_end|>
<|im_start|>assistant
<think>

</think>


```

| Kiểm tra | Kết quả |
|---|---|
| Tool result có bị tính loss không | False |
| Prompt lúc inference là prefix của text training | True |
| Số token supervised theo mode | {'decision': 37, 'all-assistant': 106, 'everything': 1194} |
| Render cả trajectory: số lượt có prefix đúng | 1/4 |

## Nhận xét của bạn

Ở decision 3 của A-0002, chỉ 37/1.194 token (khoảng 3,10%) mang loss: lời gọi `assign_vehicle` và token kết thúc `<|im_end|>`; system, user, các quyết định trước và tool result đều là context có nhãn `-100`.
Tool result phải bị loại khỏi loss vì đây là observation do môi trường trả về, còn model cần học lựa chọn hành động dựa trên observation đó; học dự đoán observation dễ khuyến khích tự viết kết quả tool.
Mode `everything` giám sát cả 1.194 token, còn `all-assistant` giám sát 106 token, nên hai mode này thay đổi mục tiêu học so với chỉ học quyết định cuối.
Prompt inference của từng decision row là prefix đúng của text train, trong khi render nguyên trajectory chỉ khớp ở lượt cuối (1/4), do chat template Qwen3 thêm khối think rỗng ở vị trí assistant cuối.
Vì vậy, tách mỗi quyết định thành một row vừa giữ lịch sử và tool result làm ngữ cảnh, vừa đặt loss đúng phần model cần sinh tại inference.

Các quan sát trên dựa trên `results/mask_audit.json` và `results/mask_everything.json`; phần diễn giải được Codex hỗ trợ soạn, cần được người học đọc hiểu trước khi nộp theo RULES.md.
