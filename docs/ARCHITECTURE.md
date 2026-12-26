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
    │   │   ├── Blockout/        Nguồn dựng cảnh & sản phẩm toàn khuôn viên
    │   │   │   ├── campus_spec.py        Thông số mét theo quy ước sơ đồ (thuần Python)
    │   │   │   ├── build_campus.py       Kịch bản dựng/xuất/render cho Blender 5.3
    │   │   │   ├── campus_mcp_server.py  Tiện ích MCP stdio cục bộ chỉ-đọc
    │   │   │   ├── smoke_test_mcp.py     Kiểm tra nhanh cho tiện ích MCP
    │   │   │   ├── Campus.blend          (đầu ra dự kiến từ build_campus.py)
    │   │   │   ├── Campus.glb            (đầu ra dự kiến từ build_campus.py)
    │   │   │   ├── Campus_Overview.png   (phối cảnh 3/4 phía đường Nguyễn Văn Cừ)
    │   │   │   └── Campus_TopView.png    (mặt bằng trực giao khớp sơ đồ)
    │   │   ├── Buildings/       Từng công trình và bộ phận kiến trúc chi tiết
    │   │   └── Props/           Ghế, biển báo, đèn và vật thể rời
    │   └── Textures/            Ảnh bề mặt dùng cho model
    ├── Unity/                   Nơi tạo dự án game sau này
    ├── docs/                    Thiết kế, khảo sát, tiến độ và kế hoạch
    ├── tests/                   Kiểm tra tài liệu, thông số campus và công cụ
    └── .github/workflows/       Chạy kiểm tra trên GitHub
```

## Cấu trúc cảnh trong `Campus.blend`

Kịch bản [build_campus.py](../Blender/Campus/Blockout/build_campus.py) gom hình học chi tiết (cửa sổ, lam chắn nắng, cửa gỗ lớn GĐ1, mái ngói, băng quả trám ngang, biểu trưng chính thức [hcmus-gate-logo.png](../Blender/Campus/Blockout/hcmus-gate-logo.png) dạng quad phẳng trắng, tán cây) bằng `bmesh` vào **20 đối tượng lưới** đặt tên rõ ràng (11 công trình theo cập nhật thực địa mới nhất của người dùng — chỉ loại bỏ `Căng tin`, giữ nguyên `C`, `H` và `GĐ2`) trong 6 collection theo đơn vị mét (`1.0 BU = 1.0 m`, trục `+/-X`, `+/-Y` theo quy ước sơ đồ mặt bằng):

1. `00_Site_and_Roads`: nền khuôn viên, đường Nguyễn Văn Cừ, vỉa hè, đường xe bãi giữ xe bên phải (`+X`), lối đi phụ / khu ATM bên trái (`-X`), trục đi bộ trung tâm, sân mở phía trái trước dãy H (vị trí cũ của Căng tin), hàng rào và 3 lối cổng (`Cổng chính 227` mở thông `X = 0.8..9.2` gắn logo chính thức, `Cổng vào bãi giữ xe`, `Khu ATM & lối phụ trái`).
2. `01_Buildings_Front`: `Building_I`, `Building_GD1`, `Building_InfoOffice`, `Building_ITCenter`.
3. `02_Buildings_Core`: `Building_F`, `Building_GD2`, `Building_B`, `Building_C`, `Canopy_CB_Vault`, `Building_A`, `Building_E`, `Building_H`.
4. `03_Landscape_and_Trees`: `Trees_TwinRows_MainPlaza`, `Trees_Courtyard_Landmarks`, `Trees_Street_and_Perimeter`.
5. `04_Street_and_Campus_Props`: `Landmark_Flagpole`, `Campus_Benches_and_Planters`, `Campus_Signage_and_StreetFurniture`.
6. `05_Lighting_and_Cameras`: ánh sáng ban ngày `Sun_Key_Daylight` cùng **đúng 5 camera xuất** (`Cam_Overview_34`, `Cam_TopView_Plan`, `Cam_EyeLevel_MainGate`, `Cam_EyeLevel_Courtyard_BA`, `Cam_EyeLevel_BuildingI_Plaza`). Các ảnh cận cảnh QA (`--qa-closeups-only`) dùng camera tạm và tự xóa sau khi render.

Viewport 3D mặc định lưu trong `Campus.blend` được đặt sẵn chế độ `SOLID` với màu theo vật liệu (`MATERIAL`), ánh sáng `STUDIO` có bóng mềm, tắt overlay/lưới gốc và đóng khung trọn mô hình ở góc 3/4 trên cao để mở file thấy ngay toàn cảnh.

## Luồng làm việc dự kiến

1. Chỉnh sửa thông số/hình học ở [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py) và [build_campus.py](../Blender/Campus/Blockout/build_campus.py), sau đó chạy lại Blender 5.3 để sinh `Campus.blend`, `Campus.glb` và ảnh kiểm tra (chi tiết lệnh tại [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md)).
2. Khi cần đi thử ở giai đoạn sau, chọn `Unity/` làm thư mục cha trong Unity Hub và đặt tên project là `HCMUS_game` (`Unity/HCMUS_game/`).
3. Xuất bản dùng trong game vào `Unity/HCMUS_game/Assets/_Project/Campus/` và kiểm tra tỷ lệ trước khi xuất hàng loạt.
4. Đưa `Assets/` cùng các file `.meta`, `Packages/` và `ProjectSettings/` vào Git. Unity tự tạo lại cache và log trên mỗi máy.

Xem [quy trình kiểm tra campus](METHODOLOGY.md) trước khi thêm chi tiết nội thất.
