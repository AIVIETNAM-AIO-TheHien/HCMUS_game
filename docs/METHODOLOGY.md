# Dựng campus từ tư liệu thực tế

## Đọc sơ đồ

Đối chiếu cổng, góc nhà và các ngã rẽ xuất hiện trong cả sơ đồ lẫn ảnh hoặc video. Ghi tên file và mốc thời gian video đã xác minh cho từng vị trí tại [CAMPUS_SURVEY.md](CAMPUS_SURVEY.md). Giữ nguyên tư liệu gốc trong `../References/`. Phân biệt rõ quy ước trục sơ đồ (`+/-X`, `+/-Y`) với phương vị địa lý đo đạc thực địa.

## Xác định tỷ lệ

Sơ đồ chỉ dẫn có thể bị co giãn. Chọn một đoạn có hai đầu dễ nhận ra hoặc chiều cao tầng chuẩn đã biết để hiệu chuẩn sao cho một đơn vị trong cảnh tương ứng một mét (`1.0 BU = 1.0 m`). Kiểm tra chéo với các trục nhìn thực tế trong ảnh/video. Đánh dấu rõ kích thước ước lượng và vùng thiếu góc chụp cho đến khi đo được ngoài thực địa.

## Dựng khối và kiểm tra

1. Đặt mặt đất và mốc gốc cố định trong [campus_spec.py](../Blender/Campus/Blockout/campus_spec.py). Dựng từng tòa thành đối tượng gom lưới sạch theo collection trong [build_campus.py](../Blender/Campus/Blockout/build_campus.py), bảo đảm khoảng trống sân và tuyến đi bộ rõ ràng.
2. Kiểm tra tự động bằng bộ test không chồng lấn, bất biến tiếp giáp và phép chiếu khung hình camera trước khi render.
3. Chạy Blender 5.3 chế độ `--smoke` rồi dựng bản đầy đủ, dùng `Campus_TopView.png` để so vị trí với `Sơ đồ trường.jpg` và `Campus_Overview.png` cùng các camera tầm mắt (`Z = 1.65 m`) để đối chiếu đường chân trời và thứ tự công trình.
4. Dùng cờ `--verify-only` để mở lại `Campus.blend` xác nhận đơn vị mét, vật liệu, viewport mặc định, camera và tính tự chứa của file trước khi chuyển giai đoạn sang Unity.
5. Khi chuyển sang Unity ở giai đoạn sau, kiểm tra một khối chuẩn cao 1 m và đi thử từ cổng vào sân để rà tỷ lệ, bậc thang và va chạm trước khi làm nội thất.
