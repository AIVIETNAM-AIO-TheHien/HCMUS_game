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
# 1. Smoke test Blender 5.3 (CPU Cycles + denoise, luôn có --python-exit-code 1)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --smoke --output-dir .pytest_cache/campus_smoke

# 2. Dựng bản chính thức đầy đủ và mở lại .blend kiểm tra
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py

# 3. Xác minh mở lại Campus.blend, cấu trúc/frustum GLB và PNG độc lập
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --verify-only

# 4. Smoke test MCP stdio gọi đủ 8/8 tool qua mcp SDK
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/smoke_test_mcp.py

# 5. Bộ kiểm tra dự án
python -m pytest -q
```

## Tiến độ & bằng chứng

- [x] Khảo sát `Sơ đồ trường.jpg`, 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` (đã giải mã) và khung hình video mốc `00:04` (`165435`, `165625`, `165704`, `170003`, `170142`).
- [x] Hiệu chỉnh đầy đủ 7 điểm rà soát và độ trung thực QA:
  - `Cam_TopView_Plan` đồng bộ 16:9 (`ortho_scale = 242 m`) bao trọn Nguyễn Văn Cừ (`-58.5 m`) và GĐ2 (`+59 m`) trong cả `Campus.glb` và `Campus_TopView.png`.
  - Cổng chính 227 hở trời đúng `vid0.jpg`, trụ trái khắc lưới 3D `227`, cánh cổng sắt tối màu và tường xanh phải khắc lưới 3D `HCMUS`.
  - Dãy C mở hành lang 5 tầng về phía `+X` giáp mái vòm C–B (`IMG_7879`, `vid10.jpg`) đồng thời giữ nhịp mặt đứng sân trong `-X`.
  - Cột cờ lùi vào trong đầu sân B–A (`Y = -7.8 m`), tách hẳn khỏi đường xe ngang; Dãy A dùng mái chính dốc nông sẫm màu kết hợp mái hiên ngói đỏ (`IMG_7886`, `IMG_7889`).
  - Xóa chồng mặt đồng phẳng tại đỉnh trụ và lan can mái Trung tâm Tin học và Tòa nhà I.
  - Tăng cường `--verify-only` kiểm tra cấu trúc nhị phân GLB, frustum `Cam_TopView_Plan` thực tế trong GLB, chữ ký/kích thước PNG và tọa độ công trình trong `.blend` mở lại.
  - Bổ sung `--python-exit-code 1` vào toàn bộ lệnh Blender trong tài liệu và mở rộng `smoke_test_mcp.py` gọi đủ 8/8 tool qua `stdio`.
- [x] Bộ kiểm tra nguồn khả chuyển pass (bao gồm test hồi quy cho GLB/PNG validator, chồng mặt mái IT/I, vị trí cột cờ, cổng 227 và 8/8 tool MCP).
- [ ] Chạy lại bản dựng chính thức Blender 5.3.1, `--verify-only` và `smoke_test_mcp.py` (8/8 tool) để tích hợp bộ artifact cuối.

## Hạn mục chờ giai đoạn sau

- Hiệu chuẩn kích thước đo đạc thực địa / phương vị địa lý thật và bổ sung chi tiết mặt đứng các khu vực thiếu ảnh cận (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái) như đã ghi tại [CAMPUS_SURVEY.md](../../CAMPUS_SURVEY.md).
- Tạo dự án Unity (`Unity/HCMUS_game/`) và kiểm tra đi thử góc nhìn thứ ba ở mốc 3 của lộ trình.
