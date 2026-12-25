# HCMUS Simulator

Game 3D góc nhìn thứ ba về đời sống sinh viên IT tại cơ sở Nguyễn Văn Cừ, Trường Đại học Khoa học Tự nhiên, ĐHQG-HCM.

**Mục tiêu đầu tiên là dựng toàn cảnh khuôn viên.** Dùng các khối đơn giản để kiểm tra vị trí, chiều cao tương đối của các dãy nhà và đường đi. Sau đó mới làm chi tiết mặt đứng và nội thất.

Nhân vật chính và phần lớn NPC có diện mạo như người thật. Chỉ một số NPC được thiết kế theo phong cách anime.

## Bắt đầu từ đâu?

| Việc cần làm | Vị trí |
| --- | --- |
| Xem sơ đồ, ảnh và video gốc trên máy | `../References/Map/`, `../References/Photos/`, `../References/Videos/` |
| Dựng các khối nhà và lối đi trong Blender | [Blender/Campus/Blockout](Blender/Campus/Blockout/) |
| Dựng công trình, vật thể và chuẩn bị bề mặt | [Buildings](Blender/Campus/Buildings/), [Props](Blender/Campus/Props/), [Textures](Blender/Textures/) |
| Tạo dự án bằng Unity Hub ở giai đoạn sau | [Unity](Unity/) |

Repo hiện có khung thư mục và tài liệu. Chưa có cảnh 3D hoặc bản game để chạy. Tư liệu khảo sát gốc nằm ngoài repo công khai và không đi kèm khi clone.

## Tài liệu

- [Tiến độ và bước tiếp theo](docs/STATUS.md)
- [Cách dựng và kiểm tra tỷ lệ campus](docs/METHODOLOGY.md)
- [Cấu trúc thư mục và chuyển model sang Unity](docs/ARCHITECTURE.md)
- [Định hướng thiết kế](docs/DECISIONS.md) và [lộ trình](docs/ROADMAP.md)

## Kiểm tra tài liệu

Chạy `python -m pytest -q` ở thư mục gốc với Python 3.11+ và pytest. Bộ kiểm tra xác nhận các tài liệu bắt buộc và liên kết nội bộ trong Markdown.
