# Kế hoạch thực thi: Mô hình khuôn viên HCMUS Nguyễn Văn Cừ (`task/campus-nvc`)

## Mục tiêu & phạm vi

- **Mục tiêu:** Dựng mô hình kiến trúc khuôn viên cơ sở Nguyễn Văn Cừ (227 Nguyễn Văn Cừ, Q.5, TP.HCM) đẹp, giàu đặc trưng mặt đứng/cảnh quan, dễ chỉnh sửa trong Blender 5.3, kèm tiện ích MCP stdio cục bộ chỉ-đọc, tài liệu tiếng Việt và kiểm tra tự động.
- **Không thuộc phạm vi:** Dự án Unity, chỉnh cấu hình toàn hệ thống, gọi mạng/API trả phí, tác vụ GPU, máy chủ chạy mã tùy ý, hay đưa tư liệu gốc (`../References/`) vào Git.

## Tệp ảnh hưởng

- Nguồn & tiện ích: `Blender/Campus/Blockout/campus_spec.py`, `build_campus.py`, `campus_mcp_server.py`, `smoke_test_mcp.py`
- Sản phẩm tích hợp: `Blender/Campus/Blockout/Campus.blend`, `Campus.glb`, `Campus_Overview.png`, `Campus_TopView.png`
- Tài liệu & kiểm tra: `docs/CAMPUS_SURVEY.md`, `README.md`, `docs/STATUS.md`, `docs/ARCHITECTURE.md`, `docs/METHODOLOGY.md`, `tests/test_campus_spec.py`, `tests/test_campus_tools.py`

## Tiêu chí nghiệm thu & lệnh kiểm tra

```powershell
# 1. Smoke test Blender 5.3 (CPU Cycles + denoise)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python Blender/Campus/Blockout/build_campus.py -- --smoke --output-dir .pytest_cache/campus_smoke

# 2. Dựng bản chính thức đầy đủ và mở lại .blend kiểm tra
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python Blender/Campus/Blockout/build_campus.py

# 3. Xác minh mở lại Campus.blend độc lập
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python Blender/Campus/Blockout/build_campus.py -- --verify-only

# 4. Smoke test MCP stdio qua mcp SDK
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/smoke_test_mcp.py

# 5. Bộ kiểm tra dự án
python -m pytest -q
```

## Tiến độ & bằng chứng

- [x] Khảo sát `Sơ đồ trường.jpg`, 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` (đã giải mã) và khung hình video mốc `00:04` (`165435`, `165625`, `165704`, `170003`, `170142`).
- [x] Thiết kế hệ thông số mét theo quy ước sơ đồ, hiệu chỉnh **Cổng vào bãi giữ xe** về phía phải (`+X`, `x≈410px`) giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học, và đặt khu ATM/lối phụ bên trái (`-X`, `x≈106px`) tại `campus_spec.py`.
- [x] Hoàn thiện kịch bản dựng cảnh Blender 5.3 gom lưới BMesh (`build_campus.py`), xử lý đường dẫn tuyệt đối `--output-dir`, mở rộng/nâng góc camera tổng quan, khử chồng mặt đồng phẳng Cycles, và cấu hình viewport mặc định Solid/Material an toàn khi chạy nền (không gọi `r3d.update()`).
- [x] Tích hợp xuất CPU bằng Blender 5.3.1 (`Campus.blend`, `Campus.glb`, `Campus_Overview.png`, `Campus_TopView.png`) và xác minh mở lại `.blend` thành công.
- [x] Kiểm chứng đủ 8 công cụ MCP chỉ-đọc qua giao thức `stdio` với `artifacts_all_present: true`.
- [x] Cập nhật tài liệu tiếng Việt và chạy bộ kiểm tra hồi quy (`tests/test_docs.py`, `tests/test_campus_spec.py`, `tests/test_campus_tools.py`).

## Hạn mục chờ giai đoạn sau

- Hiệu chuẩn kích thước đo đạc thực địa / phương vị địa lý thật và bổ sung chi tiết mặt đứng các khu vực thiếu ảnh cận (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái) như đã ghi tại [CAMPUS_SURVEY.md](../../CAMPUS_SURVEY.md).
- Tạo dự án Unity (`Unity/HCMUS_game/`) và kiểm tra đi thử góc nhìn thứ ba ở mốc 3 của lộ trình.
