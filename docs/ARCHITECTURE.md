# Cấu trúc dự án

```text
HCMUS-Simulator/                 Thư mục làm việc trên máy
├── References/                  Tư liệu gốc, nằm ngoài Git
│   ├── Map/
│   ├── Photos/
│   └── Videos/
└── HCMUS_game/                  Gốc repo
    ├── Blender/
    │   ├── Campus/
    │   │   ├── Blockout/        Mặt bằng và khối nhà sơ bộ
    │   │   ├── Buildings/       Từng công trình và bộ phận kiến trúc
    │   │   └── Props/           Ghế, biển báo, đèn và vật thể rời
    │   └── Textures/            Ảnh bề mặt dùng cho model
    ├── Unity/                   Nơi tạo dự án game sau này
    ├── docs/                    Thiết kế, tiến độ và kế hoạch
    ├── tests/                   Kiểm tra tài liệu
    └── .github/workflows/       Chạy kiểm tra trên GitHub
```

## Luồng làm việc dự kiến

1. Lưu cảnh nguồn đầu tiên ở `Blender/Campus/Blockout/Campus.blend`. Giữ file nguồn ở đây để tiếp tục chỉnh sửa.
2. Khi cần đi thử, chọn `Unity/` làm thư mục cha trong Unity Hub và đặt tên project là `HCMUS_game`. Khi đó thư mục mở bằng Hub sẽ là `Unity/HCMUS_game/`.
3. Xuất bản dùng trong game dưới dạng FBX vào `Unity/HCMUS_game/Assets/_Project/Campus/`. Kiểm tra tỷ lệ trước khi xuất hàng loạt.
4. Đưa `Assets/` cùng các file `.meta`, `Packages/` và `ProjectSettings/` vào Git. Unity tự tạo lại cache và log trên mỗi máy.

Xem [quy trình kiểm tra campus](METHODOLOGY.md) trước khi thêm chi tiết.
