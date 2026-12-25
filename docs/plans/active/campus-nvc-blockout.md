# Kế hoạch thực thi: Mô hình khuôn viên HCMUS Nguyễn Văn Cừ (`task/campus-nvc`)

## Mục tiêu & phạm vi

- **Mục tiêu:** Dựng mô hình kiến trúc khuôn viên cơ sở Nguyễn Văn Cừ (227 Nguyễn Văn Cừ, Q.5, TP.HCM) đẹp, giàu đặc trưng mặt đứng/cảnh quan, dễ chỉnh sửa trong Blender 5.3 (11 công trình theo cập nhật thực địa mới nhất của người dùng — chỉ loại bỏ Căng tin, giữ nguyên C, H và GĐ2), kèm tiện ích MCP stdio cục bộ chỉ-đọc, tài liệu tiếng Việt và kiểm tra tự động.
- **Không thuộc phạm vi:** Dự án Unity, chỉnh cấu hình toàn hệ thống, gọi mạng/API trả phí, tác vụ GPU, máy chủ chạy mã tùy ý, hay đưa tư liệu gốc (`../References/`) vào Git.

## Tệp ảnh hưởng

- Nguồn & tiện ích: `Blender/Campus/Blockout/campus_spec.py`, `build_campus.py`, `campus_mcp_server.py`, `smoke_test_mcp.py`, `hcmus-gate-logo.png`
- Sản phẩm tích hợp: `Blender/Campus/Blockout/Campus.blend`, `Campus.glb`, `Campus_Overview.png`, `Campus_TopView.png`
- Tài liệu & kiểm tra: `docs/CAMPUS_SURVEY.md`, `README.md`, `docs/STATUS.md`, `docs/ARCHITECTURE.md`, `docs/METHODOLOGY.md`, `tests/test_campus_spec.py`, `tests/test_campus_tools.py`

## Tiêu chí nghiệm thu & lệnh kiểm tra

```powershell
# 1. Smoke test Blender 5.3 (CPU Cycles + denoise, luôn có --python-exit-code 1)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --smoke --output-dir .pytest_cache/campus_smoke

# 2. Dựng bản chính thức đầy đủ và mở lại .blend kiểm tra
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py

# 3. Xác minh mở lại Campus.blend, hình học/frustum GLB, đúng 5 camera và giải mã PNG độc lập
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --verify-only

# 4. (Tùy chọn QA) Render ảnh cận cảnh Cổng 227 & GĐ1 không thêm camera vào .blend/.glb
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --qa-closeups-only --output-dir .pytest_cache/qa_closeups

# 5. Smoke test MCP stdio gọi đủ 8/8 tool qua mcp SDK
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/smoke_test_mcp.py

# 6. Bộ kiểm tra dự án
python -m pytest -q
```

## Tiến độ & bằng chứng tích hợp

- [x] Khảo sát `Sơ đồ trường.jpg`, 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC`, khung hình video mốc `00:04`, `gate-vietjack.png` và `hcmus-gate-logo.png`.
- [x] Hoàn tất mã nguồn, hình học 11 công trình, tiện ích MCP chỉ-đọc và bộ kiểm tra tự động:
  - **Ghi đè thực địa của người dùng (11 công trình):** chỉ loại bỏ khối `Căng tin` ở phía trước dãy `H` (chuyển thành sân lát gạch và thảm cây xanh mở); giữ nguyên dãy `C`, `H` và xác nhận `GĐ2` (+ lối nối có mái che sang dãy `F`) vẫn tồn tại ở góc hậu-trái.
  - **GĐ1 mặt trái (`-X`) theo `vid5.jpg`:** xóa bậc thang, lối tiếp cận phẳng ngang sân với 2 cửa lớn khung gỗ đậm cánh kính tối màu dưới mái đón cột mảnh.
  - **Cổng chính 227 & biểu trưng chính thức:** lối mở thông suốt `X = 0.8..9.2 m` thẳng trục `X = 5 m`, trụ trái `227`, cổng sắt tối màu và chuyển đổi `hcmus-gate-logo.png` (`206×65`) thành 859 quad lưới phẳng trắng chuẩn tỷ lệ trên tường xanh phải (hiển thị tốt trong Cycles, Viewport và GLB, không tăng số đối tượng).
  - **Camera & kiểm chứng:** phối cảnh 3/4 trên cao phía trước-trái (`Cam_Overview_34`) thấy rõ trục đỉnh mái `GĐ2` vượt qua đầu trái dãy `F`, giữ đúng 5 camera xuất (TopView PNG `1600×1200` 4:3 `render_ortho_scale=184 m`, GLB/blend 16:9 `ortho_scale=242 m` đủ khung tới GĐ2; cờ tùy chọn `--qa-closeups-only` đã chỉnh lùi Cổng 227 +22% và đặt góc GĐ1 phía trong hàng cây không bị che), băng quả trám trắng ngang trên sảnh Tòa nhà I (`vid6.jpg`), nâng cấp validator GLB (primitives/POSITION thực) và PNG (`zlib`/CRC-32).
- [x] Nghiệm thu tích hợp thực tế cho bản dựng 11 công trình hiện hành:
  - Dựng Blender 5.3.1 CPU Cycles (`--python-exit-code 1`) và mở lại `--verify-only`: **đạt** cho đủ 4 sản phẩm tại `Blender/Campus/Blockout/Campus.blend`, `Blender/Campus/Blockout/Campus.glb`, `Blender/Campus/Blockout/Campus_Overview.png` và `Blender/Campus/Blockout/Campus_TopView.png`.
  - `smoke_test_mcp.py` chạy thật qua `stdio`: **đạt `8/8` tool** với `artifacts_all_present: true`.
  - `python -m pytest -q`: **`20 passed`**.

## Hạn mục chờ giai đoạn sau

- Hiệu chuẩn kích thước đo đạc thực địa / phương vị địa lý thật và bổ sung chi tiết mặt đứng các khu vực thiếu ảnh cận (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái) như đã ghi tại [CAMPUS_SURVEY.md](../../CAMPUS_SURVEY.md).
- Tạo dự án Unity (`Unity/HCMUS_game/`) và kiểm tra đi thử góc nhìn thứ ba ở mốc 3 của lộ trình.
