# Trạng thái dự án

## Đã hoàn thành

- Khung thư mục nguồn Blender, vị trí dành cho Unity và [định hướng thiết kế](DECISIONS.md).
- Hồ sơ đối chiếu sơ đồ (`Sơ đồ trường.jpg`), 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` đã giải mã và khung hình video mốc `00:04` tại [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md) (đã hiệu chỉnh **Cổng vào bãi giữ xe** về phía phải `+X` giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học, phía trái `-X` là khu ATM / lối phụ, dùng `+/-X`, `+/-Y` theo quy ước sơ đồ).
- Bộ mã nguồn dựng cảnh khuôn viên cơ sở Nguyễn Văn Cừ cho Blender 5.3 và sản phẩm xuất tích hợp tại [Blender/Campus/Blockout](../Blender/Campus/Blockout/):
  - [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py), [build_campus.py](../Blender/Campus/Blockout/build_campus.py), [campus_mcp_server.py](../Blender/Campus/Blockout/campus_mcp_server.py) và [smoke_test_mcp.py](../Blender/Campus/Blockout/smoke_test_mcp.py).
  - Đã xuất và kiểm chứng tích hợp CPU bằng Blender 5.3.1: `Campus.blend`, `Campus.glb`, `Campus_Overview.png`, `Campus_TopView.png` cùng bước mở lại `.blend` xác minh thành công (`--verify-only`).
  - Đã kiểm chứng toàn bộ 8 công cụ MCP chỉ-đọc qua giao thức `stdio` với kết quả `artifacts_all_present: true`.
- Bộ kiểm tra tự động tại `tests/test_docs.py`, `tests/test_campus_spec.py` và `tests/test_campus_tools.py`.
- Kế hoạch thực thi: [plans/active/campus-nvc-blockout.md](plans/active/campus-nvc-blockout.md).

## Chờ thực hiện ở giai đoạn sau

- Hiệu chuẩn kích thước đo đạc thực địa / phương vị thực tế và bổ sung mặt đứng cho các khu vực thiếu góc chụp (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái).
- Tạo dự án Unity (`Unity/HCMUS_game/`), kiểm tra tỷ lệ đi bộ góc nhìn thứ ba, va chạm và hoàn thiện nội thất / đời sống sinh viên.

## Bước tiếp theo

Đối chiếu hiệu chuẩn kích thước thực địa theo [METHODOLOGY.md](METHODOLOGY.md) và chuẩn bị chuyển sang mốc 3 (đi thử trong Unity) trong [lộ trình](ROADMAP.md).
