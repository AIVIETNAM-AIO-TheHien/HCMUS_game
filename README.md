# HCMUS Simulator

Game 3D góc nhìn thứ ba về đời sống sinh viên IT tại cơ sở Nguyễn Văn Cừ, Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM.

**Mục tiêu hiện tại là dựng mô hình ngoại thất khuôn viên cơ sở Nguyễn Văn Cừ dễ chỉnh sửa và dễ nhận diện** (từ mặt bằng tổng thể đến đặc trưng mặt đứng, mái, cổng, cây xanh và lối đi) bằng kịch bản Blender 5.3 lặp lại được, trước khi mở rộng nội thất và đưa vào Unity.

Nhân vật chính và phần lớn NPC có diện mạo như người thật. Chỉ một số NPC được thiết kế theo phong cách anime.

## Bắt đầu từ đâu?

| Việc cần làm | Vị trí |
| --- | --- |
| Xem sơ đồ, ảnh và video gốc trên máy | `../References/Map/`, `../References/Photos/`, `../References/Videos/` |
| Đọc kết quả khảo sát, quy ước sơ đồ và lệnh dựng cảnh | [docs/CAMPUS_SURVEY.md](docs/CAMPUS_SURVEY.md) |
| Nguồn dựng cảnh Blender 5.3, sản phẩm và công cụ MCP cục bộ | [Blender/Campus/Blockout](Blender/Campus/Blockout/) |
| Dựng chi tiết công trình, vật thể rời và bề mặt | [Buildings](Blender/Campus/Buildings/), [Props](Blender/Campus/Props/), [Textures](Blender/Textures/) |
| Tạo dự án bằng Unity Hub ở giai đoạn sau | [Unity](Unity/) |

Tư liệu khảo sát gốc nằm ngoài repo công khai (`../References/`) và không đi kèm khi clone.

## Đầu ra dự kiến và lệnh dựng cảnh cục bộ

Sản phẩm tại `Blender/Campus/Blockout/`: `Campus.blend`, `Campus.glb`, `Campus_Overview.png` (góc cao toàn mặt bằng thấy rõ GĐ2), `Campus_TopView.png`, cùng hai ảnh cận cảnh QA kiểm tra chi tiết bảng hiệu cổng và lối vào GĐ1: `QA_Closeup_Gate227.png` và `QA_Closeup_GD1_West.png`.

Chạy tại thư mục gốc repo (Windows PowerShell):

```powershell
# Smoke test nhanh trong Blender 5.3 (CPU Cycles + denoise)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --smoke --output-dir .pytest_cache/campus_smoke

# Dựng đầy đủ Campus.blend, Campus.glb, Campus_Overview.png và Campus_TopView.png (thêm --render-qa-closeups để xuất luôn QA_Closeup_Gate227.png và QA_Closeup_GD1_West.png mà không lưu camera tạm)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --render-qa-closeups

# Mở lại Campus.blend để xác minh đơn vị mét, vị trí công trình, cấu trúc/khung hình GLB & PNG, đúng 5 camera và viewport
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --verify-only

# (Tùy chọn QA) Chỉ render lại QA_Closeup_Gate227.png và QA_Closeup_GD1_West.png từ Campus.blend có sẵn
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --qa-closeups-only --output-dir .pytest_cache/qa_closeups

# Chạy máy chủ MCP stdio chỉ-đọc (8 truy vấn cố định thông số khuôn viên, không chạy lệnh tùy ý)
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/campus_mcp_server.py

# Smoke test MCP stdio gọi đủ 8 tool (hoặc thêm --local-only nếu chạy bằng Python không cài mcp SDK)
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/smoke_test_mcp.py
```

## Tài liệu

- [Tiến độ và bước tiếp theo](docs/STATUS.md)
- [Khảo sát cơ sở Nguyễn Văn Cừ và lệnh dựng cảnh](docs/CAMPUS_SURVEY.md)
- [Cách dựng và kiểm tra tỷ lệ campus](docs/METHODOLOGY.md)
- [Cấu trúc thư mục và chuyển model sang Unity](docs/ARCHITECTURE.md)
- [Định hướng thiết kế](docs/DECISIONS.md) và [lộ trình](docs/ROADMAP.md)

## Kiểm tra tự động

Chạy `python -m pytest -q` ở thư mục gốc với Python 3.11+ và `pytest` (hoặc `python -m unittest discover -s tests -v` với Python tiêu chuẩn). Bộ kiểm tra xác nhận:

- Tài liệu bắt buộc và liên kết nội bộ trong Markdown ([tests/test_docs.py](tests/test_docs.py)).
- Thông số mặt bằng theo quy ước sơ đồ, vị trí Cổng vào bãi giữ xe (`+X`) và khu ATM/lối phụ (`-X`), không chồng lấn khối nhà và khung hình camera ([tests/test_campus_spec.py](tests/test_campus_spec.py)).
- Cú pháp/mô phỏng dựng toàn bộ hình học, cấu hình viewport an toàn chế độ nền, xử lý đường dẫn `--output-dir` và kiểm tra tính chỉ-đọc của công cụ MCP ([tests/test_campus_tools.py](tests/test_campus_tools.py)).
