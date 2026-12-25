# Khảo sát cơ sở Nguyễn Văn Cừ và quy trình dựng cảnh Blender

Tài liệu này ghi nhận kết quả đối chiếu tư liệu khảo sát thực tế nằm ngoài Git (`../References/` và `../CampusTools/review/`), quy ước tọa độ theo sơ đồ mặt bằng, giả định tỷ lệ, các khu vực còn thiếu góc chụp và bộ lệnh dựng cảnh lặp lại bằng Blender 5.3.

## 1. Hệ tọa độ (quy ước sơ đồ) và giả định tỷ lệ

- **Đơn vị chuẩn:** `1.0` đơn vị Blender = `1.0 m` (`METRIC`, `scale_length = 1.0`).
- **Quy ước trục theo sơ đồ mặt bằng** *(chỉ là hướng quy ước đọc từ `Sơ đồ trường.jpg`, không phải phương vị la bàn đo đạc trắc địa)*:
  - `+Y`: phía hậu / trên sơ đồ (**Dãy F** trải dài sau **H / C / B / A / E**, phía sau nữa là **GĐ2** ở góc hậu-trái).
  - `-Y`: mặt tiền / dưới sơ đồ (**đường Nguyễn Văn Cừ**, **Cổng chính 227**, **Cổng vào bãi giữ xe** bên phải, khu **ATM / lối phụ** bên trái).
  - `-X`: phía trái sơ đồ (**Tòa nhà I**, khu **ATM / lối phụ trái**, **Căng tin**, **Dãy H**, **GĐ2**).
  - `+X`: phía phải sơ đồ (**GĐ1**, **Văn phòng thông tin**, **Cổng vào bãi giữ xe**, **Trung tâm Tin học**).
  - `+Z`: chiều cao tính từ cao độ sân trường chuẩn (`Z = 0.0 m`).
- **Hiệu chuẩn tỷ lệ (ước lượng):**
  - Chưa có số đo băng thước/trắc địa thực địa nên kích thước tổng mặt bằng (`~132 m × 102 m` phần xây dựng) được hiệu chuẩn từ chiều cao tầng tiêu chuẩn giảng đường đại học tại Việt Nam (`~3.6 m/tầng` cho các dãy 5 tầng `B/C/E/F ≈ 18.5 m`, `~4.0 m/tầng` + mái dốc nông sẫm màu cho dãy `A` 3 tầng `≈ 13.85 m`, `11` tầng cho Tòa nhà `I ≈ 39.5 m`), đối chiếu chặt tỷ lệ mặt bằng trên `Sơ đồ trường.jpg` và tầm nhìn thực tế trong ảnh/video.

## 2. Tư liệu đã đối chiếu và quan sát thực tế

Toàn bộ ảnh/video gốc được giữ nguyên ngoài Git; các ảnh `IMG_7875.HEIC`–`IMG_7904.HEIC` (30 file) đã được giải mã kiểm chứng cùng các khung hình video tại mốc `00:04`:

| Nguồn tư liệu | Mốc / vị trí | Quan sát kiến trúc thực tế |
| --- | --- | --- |
| `../References/Map/Sơ đồ trường.jpg` | Mặt bằng tổng thể | Đường Nguyễn Văn Cừ dọc mép dưới (`-Y`); **Cổng chính 227** ở giữa (`x≈275px`) thẳng hàng cây đôi và cột cờ; **CỔNG VÀO BÃI GIỮ XE** nằm bên phải (`+X`, `x≈410px`) giữa **GĐ1 / Văn phòng thông tin** và **Trung tâm Tin học**; mép trái (`-X`, `x≈106px`) là khu **ATM / lối phụ** cạnh Tòa nhà I (không có nhãn bãi giữ xe). Dãy **F** trải dài toàn bộ phía hậu (`+Y`) nối liền **H / C / B / A / E**, **Căng tin** ở biên trái và **GĐ2** ở góc hậu-trái. |
| `../References/Videos/20261225_165435.mp4` | `00:04` | Cổng chính 227 **hở phía trên** (không có mái bắc ngang), trụ cổng trắng bên trái gắn số `227`, cánh cổng sắt tối màu mở vào trong, trụ trắng trung gian và mảng tường bảng hiệu xanh dương bên phải mang chữ `HCMUS` cùng biểu trưng trường (khớp `vid0.jpg`). |
| `../References/Videos/20261225_165625.mp4` | `00:04` | Tòa nhà I với hệ cột sảnh lớn màu đỏ cam thông tầng, bậc tam cấp rộng và mảng lam ô quả trám (diamond lattice) màu trắng. |
| `../References/Videos/20261225_165704.mp4` | `00:04` | GĐ1 màu kem 2 tầng với nhịp lam chắn nắng đứng màu đỏ gạch nổi bật. |
| `../References/Videos/20261225_170003.mp4` | `00:04` | Hai hàng cây bóng mát cổ thụ dọc sân trước kèm ghế đá trắng. |
| `../References/Videos/20261225_170142.mp4` | `00:04` | Bảng `"NHÀ XE CÁN BỘ NHÂN VIÊN"` ở đầu mái vòm và mái vòm cong C–B. |
| `../CampusTools/review/video.jpg`, `vid0.jpg`..`vid10.jpg` | Contact sheet bổ trợ | Khớp góc toàn cảnh Cổng 227 hở trời, Tòa nhà I 11 tầng băng cửa kính ngang, GĐ1, dãy A mái trên sẫm kèm hiên đỏ, dãy B và hành lang mở dãy C giáp mái vòm C–B (`vid10.jpg`). |
| `../References/Photos/IMG_7877.HEIC`, `IMG_7895.HEIC` | Hẻm sau Tòa nhà I & trục C–B | Mặt sau Tòa nhà I quay thẳng vào đầu trước dãy C và trục mái vòm C–B; nổi bật mảng tường nhấn dọc màu đỏ cam, băng rôn xanh-trắng tầng trệt và dãy ghế đá trắng dọc hẻm. |
| `../References/Photos/IMG_7879.HEIC`, `IMG_7881.HEIC`, `IMG_7895.HEIC`, `IMG_7896.HEIC` | Dãy C & mái vòm C–B | Mái vòm cong tối màu có các ô lấy sáng trắng chạy suốt giữa đỉnh dãy C và B; mặt phải (`+X`) dãy C có hành lang mở nhiều tầng quay trực tiếp vào lòng mái vòm; cổng vòm trắng-xanh `"NHÀ XE CÁN BỘ NHÂN VIÊN"`; dãy C có dải kính cầu thang dọc khung đồng và chữ `C` đỏ; sâu bên trong là khu bàn ghế gỗ tự học. |
| `../References/Photos/IMG_7875.HEIC`, `IMG_7876.HEIC`, `IMG_7883.HEIC`, `IMG_7887.HEIC`, `IMG_7888.HEIC` | Dãy B, cột cờ & sân B–A | Dãy B 5 tầng màu kem hành lang mở hướng vào sân B–A, chữ `B` đỏ ở góc tường và cờ đỏ nhỏ treo dọc lan can; cột cờ trên bệ đá tròn giật cấp đặt ngay đầu sân B–A (lọt vào trong sân, tránh đường xe ngang); bảng sơ đồ gần góc dãy B. |
| `../References/Photos/IMG_7884.HEIC`, `IMG_7886.HEIC`, `IMG_7889.HEIC`, `IMG_7890.HEIC`, `IMG_7893.HEIC`, `IMG_7899.HEIC` | Dãy A | Kiến trúc Đông Dương 3 tầng tường vàng kem ấm, **mái chính trên cùng dốc nông sẫm màu** có kèo gỗ tam giác sơn trắng đỡ mái hiên đua sâu, tương phản với **mái hiên ngói đỏ tầng trệt** trên cột vuông kèm chóp mái trên cửa và **đai mái ngói đỏ tầng 2**, cửa chớp gỗ sẫm màu và chữ `A` đỏ. |
| `../References/Photos/IMG_7890.HEIC`, `IMG_7891.HEIC`, `IMG_7892.HEIC`, `IMG_7893.HEIC` | Dãy F & cây cổ thụ sân B–A | Cây cổ thụ tán rất rộng trong bồn gạch đỏ trước mặt dãy F; dãy F 5 tầng trải dài phía hậu, có khối sảnh trung tâm nhô nhẹ gắn chữ `F` đỏ và mái đón màu đỏ đô mang dòng chữ `"TRƯỜNG ĐẠI HỌC KHOA HỌC TỰ NHIÊN"`. |
| `../References/Photos/IMG_7885.HEIC`, `IMG_7898.HEIC`, `IMG_7901.HEIC`, `IMG_7903.HEIC`, `IMG_7904.HEIC` | Dãy E & hẻm A–E | Dãy E 5 tầng hành lang mở màu kem, góc ban công gắn chữ `E` đỏ, vách kính cầu thang đứng quay sang dãy A, bậc tam cấp gạch đỏ và cây cổ thụ lớn trong bồn gạch đỏ sát góc nối dãy F. |
| `../References/Photos/IMG_7882.HEIC` | Khu Căng tin & sân trong dãy C | Thấy khối 2 tầng tường vàng kem mái hiên đỏ phía trái đối diện dãy C qua lối đi lát gạch và cây xanh. |

## 3. Các khoảng trống tư liệu (đã đánh dấu rõ)

1. **Dãy H và Giảng đường 2 (GĐ2):** chưa có ảnh cận mặt đứng riêng; vị trí, tỷ lệ khối và lối nối dãy F bám theo `Sơ đồ trường.jpg`.
2. **Trung tâm Tin học, Văn phòng thông tin và Cổng vào bãi giữ xe (`+X`):** thiếu ảnh trực diện góc cực phải mặt đường Nguyễn Văn Cừ; đặt Cổng vào bãi giữ xe giữa GĐ1/Văn phòng thông tin và Trung tâm Tin học đúng nhãn `x≈410px` trên sơ đồ và dựng khối Trung tâm Tin học 6 tầng hiện đại theo vị trí sơ đồ.
3. **Khu ATM / lối phụ trái (`-X`), mặt hậu dãy F (`+Y`) và đo đạc thực địa:** quy ước trục chỉ theo sơ đồ mặt bằng (không phải phương vị la bàn khảo sát); kích thước tổng khuôn viên là ước lượng hiệu chuẩn và cần rà lại khi đo thực tế hoặc đi thử trong Unity.

## 4. Bảng tổng hợp khối công trình (`campus_spec.py`)

Nguồn thông số duy nhất nằm tại [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py), dùng chung bởi [build_campus.py](../Blender/Campus/Blockout/build_campus.py), [campus_mcp_server.py](../Blender/Campus/Blockout/campus_mcp_server.py) và bộ kiểm tra tự động:

| Mã | Công trình | Khu vực (theo sơ đồ) | Tầng | Cao ước lượng (m) | Kích thước X × Y (m) | Mức tư liệu |
| --- | --- | --- | ---: | ---: | --- | --- |
| `I` | Tòa nhà I | Trước-trái (`-X, -Y`) | 11 | 39.5 | 38.0 × 17.0 | Video `00:04` + ảnh hẻm sau |
| `GD1` | Giảng đường 1 | Trước-phải (`+X, -Y`) | 2 | 10.8 | 16.5 × 16.0 | Video `00:04` |
| `INFO` | Văn phòng thông tin | Trước-phải (`+X, -Y`) | 2 | 7.4 | 7.5 × 8.0 | Sơ đồ + thoáng video |
| `IT` | Trung tâm Tin học | Biên xa phải (`+X`) | 6 | 21.5 | 14.5 × 30.0 | Sơ đồ |
| `F` | Dãy F | Hậu (`+Y`) | 5 | 18.5 | 108.0 × 11.0 | Ảnh HEIC trực tiếp |
| `B` | Dãy B | Lõi giữa | 5 | 18.5 | 11.0 × 47.0 | Ảnh HEIC trực tiếp |
| `C` | Dãy C | Lõi giữa | 5 | 18.5 | 11.0 × 47.0 | Ảnh HEIC trực tiếp |
| `A` | Dãy A | Lõi giữa | 3 | 13.85 | 11.0 × 42.5 | Ảnh HEIC trực tiếp |
| `E` | Dãy E | Lõi giữa | 5 | 18.5 | 11.0 × 45.0 | Ảnh HEIC trực tiếp |
| `H` | Dãy H | Hậu-trái (`-X, +Y`) | 4 | 15.5 | 13.0 × 18.0 | Sơ đồ |
| `CANTEEN` | Căng tin | Biên trái (`-X`) | 2 | 8.4 | 13.0 × 27.0 | Sơ đồ + ảnh `IMG_7882` |
| `GD2` | Giảng đường 2 | Góc hậu-trái (`-X, +Y`) | 2 | 11.2 | 20.0 × 10.0 | Sơ đồ |

## 5. Đầu ra mục tiêu và lệnh dựng / kiểm tra tái sử dụng

Sản phẩm đầu ra tạo trong `Blender/Campus/Blockout/`:
- `Campus.blend` (đơn vị mét, 6 collection sạch, viewport mặc định Solid + màu vật liệu + bóng studio + tắt overlay + khung trọn khuôn viên góc 3/4 trên cao)
- `Campus.glb` (tự chứa, mang đủ vật liệu PBR và camera)
- `Campus_Overview.png` (phối cảnh 3/4 trên cao từ phía đường Nguyễn Văn Cừ, 1920×1080, CPU Cycles + denoise)
- `Campus_TopView.png` (mặt bằng trực giao 1920×1080 đồng bộ khung hình với camera `Cam_TopView_Plan` trong `Campus.glb`, khớp hướng `Sơ đồ trường.jpg`, CPU Cycles + denoise)

Lệnh chạy cục bộ từ thư mục gốc repo (Windows PowerShell — luôn dùng `--python-exit-code 1` trước `--python` để Blender trả mã khác 0 khi script gặp lỗi):

```powershell
# 1. Smoke test nhanh trong Blender 5.3 (CPU Cycles 8 samples + denoise, lưu tạm)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --smoke --output-dir .pytest_cache/campus_smoke

# 2. Dựng bản chính thức đầy đủ (tạo Campus.blend, Campus.glb, Campus_Overview.png, Campus_TopView.png và mở lại .blend kiểm tra)
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py

# 3. Chỉ mở lại Campus.blend để xác minh hình học, vị trí công trình, cấu trúc/frustum GLB & PNG, viewport và camera
& "E:\Blender 5.3\blender.exe" --background --factory-startup --python-exit-code 1 --python Blender/Campus/Blockout/build_campus.py -- --verify-only

# 4. Smoke test công cụ MCP stdio chỉ-đọc (gọi đủ 8 truy vấn cố định qua mcp SDK)
& "..\CampusTools\venv\Scripts\python.exe" Blender/Campus/Blockout/smoke_test_mcp.py

# 5. Kiểm tra nguồn khả chuyển
python -m pytest -q
```
