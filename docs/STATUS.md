# Trạng thái dự án

## Đã hoàn thành

- Khung thư mục nguồn Blender, vị trí dành cho Unity và [định hướng thiết kế](DECISIONS.md).
- Hồ sơ đối chiếu sơ đồ (`Sơ đồ trường.jpg`), 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` đã giải mã và khung hình video mốc `00:04` tại [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md) (đã hiệu chỉnh **Cổng chính 227** hở trời với trụ trái `227` và tường xanh `HCMUS` bên phải, **Cổng vào bãi giữ xe** ở `+X` giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học, khu **ATM / lối phụ** ở `-X`, hành lang mở dãy C quay vào mái vòm C–B, mái trên dốc nông sẫm màu + hiên ngói đỏ dãy A và cột cờ lùi vào đầu sân B–A).
- Bộ mã nguồn dựng cảnh khuôn viên cơ sở Nguyễn Văn Cừ cho Blender 5.3 và tiện ích MCP chỉ-đọc tại [Blender/Campus/Blockout](../Blender/Campus/Blockout/):
  - [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py), [build_campus.py](../Blender/Campus/Blockout/build_campus.py), [campus_mcp_server.py](../Blender/Campus/Blockout/campus_mcp_server.py) và [smoke_test_mcp.py](../Blender/Campus/Blockout/smoke_test_mcp.py).
  - Kịch bản `--verify-only` đã được tăng cường kiểm tra vị trí công trình/cột cờ trong `.blend` mở lại, cấu trúc nhị phân và frustum `Cam_TopView_Plan` trong `Campus.glb` (16:9 không cắt đường Nguyễn Văn Cừ hay GĐ2), cùng chữ ký/kích thước PNG.
  - Smoke test MCP stdio (`smoke_test_mcp.py`) đã được mở rộng để gọi và kiểm chứng đủ cả 8/8 tool chỉ-đọc qua giao thức `stdio` (lượt tích hợp trước đã xác nhận đăng ký đủ 8 tool và gọi 4/8 tool với `artifacts_all_present: true`; lượt tích hợp kế tiếp sẽ chạy lại full 8/8 tool cùng bản xuất Blender 5.3.1 sau các chỉnh sửa rà soát).
- Bộ kiểm tra tự động tại `tests/test_docs.py`, `tests/test_campus_spec.py` và `tests/test_campus_tools.py`.
- Kế hoạch thực thi: [plans/active/campus-nvc-blockout.md](plans/active/campus-nvc-blockout.md).

## Chờ thực hiện ở giai đoạn sau

- Chạy lại lượt xuất Blender 5.3.1 (`--python-exit-code 1`), `--verify-only` và smoke test MCP 8/8 tool qua `stdio` để tích hợp bộ artifact cuối sau đợt sửa rà soát.
- Hiệu chuẩn kích thước đo đạc thực địa / phương vị thực tế và bổ sung mặt đứng cho các khu vực thiếu góc chụp (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái).
- Tạo dự án Unity (`Unity/HCMUS_game/`), kiểm tra tỷ lệ đi bộ góc nhìn thứ ba, va chạm và hoàn thiện nội thất / đời sống sinh viên.

## Bước tiếp theo

Chạy lại bộ lệnh Blender 5.3 (`--python-exit-code 1`) và `smoke_test_mcp.py` (8/8 tool) ghi trong [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md), đối chiếu trực quan sản phẩm mới, sau đó chuẩn bị hiệu chuẩn thực địa và chuyển sang mốc 3 trong [lộ trình](ROADMAP.md).
