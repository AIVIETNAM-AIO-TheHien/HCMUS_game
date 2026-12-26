# Trạng thái dự án

## Đã hoàn thành

- Khung thư mục nguồn Blender, vị trí dành cho Unity và [định hướng thiết kế](DECISIONS.md).
- Hồ sơ đối chiếu sơ đồ (`Sơ đồ trường.jpg`), **cập nhật thực địa từ người dùng** (chỉ loại bỏ khối `Căng tin` phía trước dãy `H`, để trống làm sân lát gạch và cây xanh mở; giữ nguyên dãy `C`, `H` và xác nhận `GĐ2` + lối nối sang `F` vẫn tồn tại), 30 ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` đã giải mã, khung hình video mốc `00:04`, `gate-vietjack.png` và biểu trưng chính thức [hcmus-gate-logo.png](../Blender/Campus/Blockout/hcmus-gate-logo.png) tại [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md).
- Bộ mã nguồn dựng cảnh 11 công trình cho Blender 5.3, tiện ích MCP chỉ-đọc và bộ sản phẩm hoàn chỉnh tại [Blender/Campus/Blockout](../Blender/Campus/Blockout/):
  - Mã nguồn & tiện ích: [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py), [build_campus.py](../Blender/Campus/Blockout/build_campus.py), [campus_mcp_server.py](../Blender/Campus/Blockout/campus_mcp_server.py), [smoke_test_mcp.py](../Blender/Campus/Blockout/smoke_test_mcp.py) và biểu trưng [hcmus-gate-logo.png](../Blender/Campus/Blockout/hcmus-gate-logo.png).
  - Sản phẩm đã dựng và xác minh: `Blender/Campus/Blockout/Campus.blend`, `Blender/Campus/Blockout/Campus.glb`, `Blender/Campus/Blockout/Campus_Overview.png` và `Blender/Campus/Blockout/Campus_TopView.png`.
  - Chi tiết kiến trúc & kiểm chứng đã hoàn tất:
    - **11 công trình** (`I`, `GD1`, `INFO`, `IT`, `F`, `GD2`, `B`, `C`, `A`, `E`, `H`), chỉ loại bỏ khối `Căng tin` phía trước dãy `H` (để trống làm sân lát gạch và mảng cây xanh mở), giữ nguyên `C`, `H` và `GĐ2` + lối nối có mái che sang `F`.
    - **GĐ1 mặt trái (`-X`)** đúng `vid5.jpg`: phẳng ngang sân không bậc thang, khoảng tiếp cận thông thoáng với **2 cửa lớn khung gỗ đậm cánh kính tối màu** đặt song song dưới mái đón cột mảnh.
    - **Cổng chính 227** mở thông suốt `X = 0.8..9.2 m` thẳng vạch sang đường/trục đi bộ chính, trụ trái `227`, cổng sắt tối màu và gắn **biểu trưng chính thức `hcmus-gate-logo.png` (`206×65`)** trên tường xanh phải bằng 859 quad lưới phẳng trắng chuẩn tỷ lệ (hiển thị đồng nhất ở Cycles, Viewport và GLB, không tăng số đối tượng).
    - Góc phối cảnh 3/4 trên cao phía trước-trái (`Cam_Overview_34`, `-X`) thấy rõ trục đỉnh mái `GĐ2` vượt qua đầu trái dãy `F`, giữ **đúng 5 camera xuất** (TopView PNG `1600×1200` 4:3 `render_ortho_scale=184 m`, GLB/blend 16:9 `ortho_scale=242 m` đầy khung từ Nguyễn Văn Cừ tới GĐ2; cờ tùy chọn `--qa-closeups-only` cho 2 ảnh cận cảnh QA đã chỉnh lùi Cổng 227 +22% và đặt góc GĐ1 phía trong hàng cây không bị che mà không ghi thêm camera), băng quả trám trắng ngang trên sảnh Tòa nhà I theo `vid6.jpg`, và siết chặt bộ kiểm tra nhị phân GLB + PNG (`zlib`/CRC-32).
  - Kết quả tích hợp thực tế cho bản dựng 11 công trình hiện hành:
    - Dựng Blender 5.3.1 CPU Cycles (`--python-exit-code 1`) và mở lại `--verify-only`: **đạt** (xác minh 20 lưới gom BMesh, đúng 5 camera, vị trí 11 công trình, cấu trúc/frustum GLB và giải mã PNG).
    - Kiểm thử MCP thật qua `stdio` (`smoke_test_mcp.py`): **đạt `8/8` tool** với `artifacts_all_present: true`.
    - Bộ kiểm tra tự động `python -m pytest -q`: **`20 passed`** (`tests/test_docs.py`, `tests/test_campus_spec.py`, `tests/test_campus_tools.py`).
- Kế hoạch thực thi: [plans/active/campus-nvc-blockout.md](plans/active/campus-nvc-blockout.md).

## Chờ thực hiện ở giai đoạn sau

- Hiệu chuẩn kích thước đo đạc thực địa / phương vị thực tế và bổ sung mặt đứng cho các khu vực thiếu góc chụp (`H`, `GĐ2`, `Trung tâm Tin học`, `Văn phòng thông tin`, khu ATM trái).
- Tạo dự án Unity (`Unity/HCMUS_game/`), kiểm tra tỷ lệ đi bộ góc nhìn thứ ba, va chạm và hoàn thiện nội thất / đời sống sinh viên.

## Bước tiếp theo

Hiệu chuẩn thực địa cho các khu vực thiếu ảnh cận và chuyển sang mốc 3 trong [lộ trình](ROADMAP.md) (tạo dự án Unity và kiểm tra đi thử góc nhìn thứ ba).
