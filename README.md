# Phòng ảnh • Phục hồi và tìm kiếm ảnh

Ứng dụng Streamlit chạy trên CPU. `app.py` điều khiển bốn bước. `interface.py` và `style.css` hiển thị thanh điều hướng, ảnh mẫu và các nút thao tác. Các thuật toán nằm trong `processing/`. Có thể xem trước kết quả trong `outputs/demo/` mà không cần tải mô hình.

## Khởi động trên Windows

1. Cài Python 3.12 bản 64 bit, gồm Python Launcher (lệnh `py`).
2. Giải nén toàn bộ dự án. Giữ nguyên thư mục `.streamlit`, `assets` và `outputs/demo`.
3. Nhấp đúp `run.bat`. Lần đầu chương trình tạo môi trường ảo và cài thư viện. Giữ cửa sổ lệnh mở trong lúc dùng web.
4. Nếu trình duyệt chưa tự mở, truy cập [localhost:8501](http://localhost:8501) hoặc địa chỉ được in trong cửa sổ lệnh. Nhấn Ctrl+C trong cửa sổ đó để dừng.

Nếu dùng PowerShell thay cho file bat, mở terminal tại thư mục chứa `app.py` rồi chạy lần lượt các lệnh sau.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address localhost
```

Trên Linux hoặc macOS, dùng Python 3.12 và chạy tại thư mục gốc của dự án.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address localhost
```

## Thử cả bốn bước trên trình duyệt

1. **Căn chỉnh.** Bấm lần lượt hình Bình nước 1 và Bình nước 2 rồi bấm Ghép ảnh. Xem trạng thái, mở mục Ảnh 1 và 2 để xem kết quả lọc điểm và vùng hợp lệ. Bấm Tiếp tục phục hồi. Có thể kết hợp ảnh mẫu với ảnh từ máy. Kéo thả hoặc bấm chọn tệp để thêm ảnh JPG, PNG hoặc WebP. Bấm Bỏ ảnh để loại từng ảnh. Bấm Làm mốc dưới ảnh cần đưa lên đầu. Tối đa 3 ảnh và mỗi ảnh phải có vùng chung với ảnh mốc. Khi đã ghép, bấm Đổi ảnh để quay lại khâu chọn ảnh.
2. **Phục hồi.** Với ảnh mẫu bình nước, giữ mức nhiễu 20 và mức lọc 10, bấm Khử nhiễu. Kéo vị trí vùng cắt để xem cùng một chi tiết trên ba ảnh. Khi thay đổi thông số cần bấm Khử nhiễu lần nữa. Với ảnh vốn có nhiễu, giữ mức mô phỏng 0. Bấm Tiếp tục xử lý độ sâu.
3. **Độ sâu.** Chờ mô hình chạy, chuyển độ mờ từ 9 lên 16. Quan sát chữ phía sau bình, đường biên và vùng chọn mềm. Tải riêng hai ảnh PNG nếu cần. Điền tên cảnh rồi bấm Lưu và tìm kiếm.
4. **Tìm kiếm.** Phiên mới có sẵn ảnh phục hồi của ba lô và giày từ bộ mẫu. Mục Thêm ảnh trực tiếp cho phép tìm ảnh mới ngay từ bước 4. Mỗi tệp thêm là một mục riêng. Ảnh tải trực tiếp không có bản làm mờ. Nhập `a black water bottle on a table`, bấm Tìm ảnh. Thử thêm `a pair of blue sneakers` và `a black backpack on a blue stool`. Ứng dụng hỗ trợ **tiếng Anh**, dùng ảnh phục hồi để xếp hạng theo cosine. Bật Hiển thị ảnh hiệu ứng để xem phiên bản làm mờ của từng cảnh. Kết quả cho câu dài được tính với tối đa 77 token của CLIP.

**Thử với phong cảnh.** Khi chưa chọn ảnh, bấm Dùng cặp ảnh mẫu rồi Ghép ảnh. Đây là hai phần có vùng chồng lấp cắt từ cùng một ảnh minh họa. Để đánh giá hai góc chụp thực, dùng cặp ảnh bình nước. Bấm Hướng dẫn ở đầu trang để xem lại các thao tác.

**Lưu và mở lại.** Ở bước 4, bấm Tải bộ sưu tập ZIP trước khi đóng hoặc tải lại trang. Mở ứng dụng, vào thẳng bước 4, chọn Nhập bộ sưu tập, tải đúng tệp ZIP lên, đợi tên tệp hiện ra rồi bấm Nhập ZIP và lập chỉ mục. Một lần nhập thành công thay thế các cảnh trong phiên. Để thử nhanh có thể chọn `outputs/demo/bo_suu_tap.zip`. Mở Quản lý ảnh để xóa từng cảnh hoặc thêm lại ảnh mẫu. Bộ sưu tập phục vụ demo nhỏ, tối đa 128 MB và 32 triệu pixel tính trên ảnh dùng cho tìm kiếm.

**Kiểm tra lỗi.** Bấm lần lượt Ba lô và Giày thể thao rồi ghép. Nếu thấy rejected, bấm Chỉ dùng ảnh đầu hoặc đổi bộ ảnh. Thử tìm với truy vấn chỉ có khoảng trắng rồi nhập lại một câu tiếng Anh. Nếu tệp ZIP bị từ chối, dùng tệp đã tải ở bước 4. Khi không nạp được mô hình, kiểm tra Internet hoặc dùng hướng dẫn bên dưới. Các cảnh trong bộ sưu tập của phiên được giữ nguyên nếu nhập ZIP thất bại.

## Mô hình


Lần đầu cần Internet để tải mô hình. Ứng dụng dùng hai bộ trọng số tổng cộng khoảng 705 MB, ngoài dung lượng của thư viện. Transformers lưu bản tải về trong bộ nhớ đệm. Khi dùng máy khác, tải lại hoặc chuẩn bị các tệp cục bộ theo bảng dưới. Có thể mở sẵn các ảnh kết quả trong `outputs/demo/` ngay sau khi giải nén.

| Mô hình | Chỗ đặt nếu tải thủ công | Tệp cần lấy từ trang Files and versions |
|---|---|---|
| [Depth Anything V2 Small](https://huggingface.co/depth-anything/Depth-Anything-V2-Small-hf/tree/main) | `models/depth/` | `config.json`, `preprocessor_config.json`, `model.safetensors` |
| [CLIP ViT-B/32](https://huggingface.co/openai/clip-vit-base-patch32/tree/main) | `models/clip/` | `config.json`, `preprocessor_config.json`, `pytorch_model.bin`, `tokenizer.json`, `tokenizer_config.json`, `special_tokens_map.json`, `merges.txt`, `vocab.json` |

Nếu thư mục mô hình cục bộ tồn tại, chương trình ưu tiên đọc nó. Nếu có thông báo thiếu mô hình, bổ sung đủ các tệp hoặc đổi tên thư mục đó để dùng cơ chế tải tự động.

## Chạy thử trong terminal

Để tái tạo kết quả mẫu bằng dòng lệnh, dùng `python demo.py` trong môi trường đã kích hoạt hoặc `.\.venv\Scripts\python.exe demo.py` trên Windows. Lệnh tạo thư mục mới và không thay đổi bộ ảnh mẫu mà web đang đọc.

1. Ghép `binh_01.webp` và `binh_02.webp` với ảnh thứ nhất làm mốc. Ảnh gốc trong `assets/images/` do người dùng cung cấp, tương ứng 1000002476 và 1000002477. Hai ảnh đơn `ba_lo.webp` và `giay.webp` tương ứng 1000002474 và 1000002475. Bốn ảnh được giữ nguyên dữ liệu và đặt đuôi .webp đúng với định dạng thực tế.
2. Lấy ảnh ghép làm mốc sạch cho thí nghiệm. Tạo nhiễu Gaussian với độ lệch chuẩn 20 trên thang 0–255, seed 42. Chạy Gaussian blur và Non-Local Means trên cùng bản nhiễu. Ảnh đơn chạy khử nhiễu trực tiếp.
3. Đưa kết quả Non-Local Means qua Depth Anything. Tạo vùng giữ nét mềm, biên và ảnh hiệu ứng. Mức mờ mặc định là 9.
4. CLIP lập chỉ mục từ ba ảnh phục hồi. Dùng các câu tiếng Anh về bình, ba lô và giày để xếp hạng ba cảnh. Xem điểm trong `search.json`. Điểm cosine càng cao thì cảnh càng phù hợp theo mô hình.

Mỗi lần chạy ghi vào một thư mục mới trong `outputs/`. Dòng cuối in đường dẫn kết quả. Đặt `--output ten_thu_muc` nếu muốn dùng thư mục trống cụ thể.

## Các lệnh thử khác

Trong ví dụ bên dưới, dùng `python` khi đã kích hoạt môi trường ảo. Trong PowerShell có thể thay `python` bằng `.\.venv\Scripts\python.exe`.

```powershell
# Mở bộ sưu tập có sẵn và dựng lại chỉ mục bằng CLIP.
python demo.py --collection outputs/demo/bo_suu_tap.zip --query "a pair of blue sneakers"

# Một ảnh tự chọn. Mặc định giữ nguyên đầu vào của bước khử nhiễu.
python demo.py assets/images/ba_lo.webp --blur 14 --query "a backpack"

# Cặp bình đen. Thêm nhiễu sau khi ghép để so với ảnh mốc.
python demo.py assets/images/binh_01.webp assets/images/binh_02.webp --noise 20 --blur 9

# Cặp khác cảnh. Lệnh đầu báo lỗi, lệnh sau cho phép dùng ảnh đầu.
python demo.py assets/images/ba_lo.webp assets/images/giay.webp
python demo.py assets/images/ba_lo.webp assets/images/giay.webp --reference

# Kiểm tra truy vấn chỉ chứa khoảng trắng.
python demo.py --collection outputs/demo/bo_suu_tap.zip --query "   "
```

Với ba ảnh, truyền ba đường dẫn liên tiếp. Đặt ảnh có phần chung với cả hai tấm kia ở vị trí đầu. Ví dụ `python demo.py giua.jpg trai.jpg phai.jpg`. Khi nhập đường dẫn riêng, một lượt xử lý tạo một cảnh. Chạy mặc định với bộ ảnh đi kèm để thử xếp hạng nhiều cảnh. Tùy chọn `--noise 0` tắt nhiễu mô phỏng, `--blur 0` giữ nguyên ảnh phục hồi.

## Đọc kết quả

| Tệp trong mỗi cảnh | Ý nghĩa |
|---|---|
| `pair_1_2/`, `pair_1_3/` | Ghép cặp trước lọc, sau lọc, inlier, ảnh chồng và vùng pixel hợp lệ của ảnh biến đổi. Mỗi hình vẽ tối đa 60 đường. |
| `canvas.png`, `valid_mask.png`, `source.png` | Khung ghép, vùng có dữ liệu thật và ảnh sau khi cắt viền. Với ảnh đơn, source là ảnh đã đọc. |
| `input.png`, `gaussian.png`, `restored.png` | Đầu vào phục hồi, phương pháp mốc và phương pháp được chuyển sang bước tiếp theo. |
| `crop.png` | Các vùng cắt từ trái sang phải gồm ảnh sạch nếu có, ảnh đầu vào, Gaussian rồi Non-Local Means. |
| `clean.png`, `diff_*.png` | Khi có ảnh sạch, lưu cả mốc và sai khác tuyệt đối theo từng kênh màu. |
| `depth.png`, `mask.png`, `outline.png` | Độ sâu tương đối, hệ số giữ nét và đường biên tại mức giữ nét 50%. |
| `effect.png`, `effect_16.png` | Ảnh hiệu ứng đã chọn và ví dụ mờ 16 riêng cho cảnh bình trong demo. |
| `summary.json` | Trạng thái ghép, số cặp, tham số và PSNR khi có mốc. |

Trong thư mục kết quả chung, `bo_suu_tap.zip` chứa tên cảnh cùng ảnh phục hồi và ảnh hiệu ứng. Tệp ZIP xuất từ web còn hỗ trợ ảnh thêm trực tiếp, mỗi ảnh lưu thành một original.png. Khi đọc lại, chương trình tính lại các vector từ ảnh phục hồi hoặc ảnh thêm trực tiếp. Thư mục `outputs/demo/` là lần chạy mẫu đóng gói sẵn.

## Các hàm được gọi từ app.py

Các hàm xử lý nhận ảnh RGB dạng mảng NumPy uint8, kích thước cao × rộng × 3. Hàm `read_photo` trong `processing/image_io.py` tự xoay ảnh theo thông tin hướng chụp và thu cạnh dài về tối đa 1152 pixel. Giao diện dùng st.session_state để giữ các kết quả trong phiên làm việc.

| Tệp | Các hàm chính |
|---|---|
| `processing/stitching.py` | `stitch_images(images)` trả trạng thái, lý do, ảnh và chẩn đoán từng cặp. Nếu rejected, cho người dùng chọn ảnh đầu hoặc tải lại. |
| `processing/restoration.py` | `restore_image(image, noise_sigma=0, strength=10, clean=None)` trả ảnh và điểm. Có thể truyền ảnh sạch đã căn khớp để so với ảnh nhiễu có sẵn. `compare_crop` lấy cùng một vùng. |
| `processing/depth.py` | Gọi `estimate_depth` một lần cho mỗi ảnh phục hồi. Dùng lại bản đồ với `apply_effect` khi thay đổi độ mờ, ngưỡng hoặc độ mềm. |
| `processing/search.py` | Ảnh đã xử lý dùng `name`, `restored`, `effect`. Ảnh thêm trực tiếp dùng `name`, `original`. `build_index` tạo bảng vector. `search_images` trả vị trí và điểm từng cảnh. `export_collection` và `read_collection` làm việc với dữ liệu ZIP trong bộ nhớ. |

## Tài nguyên giao diện

- Ảnh núi dùng thử ghép trong `assets/ui/mountain.jpg` lấy từ [Unsplash](https://images.unsplash.com/photo-1506905925346-21bda4d32df4?w=1800&q=85) theo [giấy phép Unsplash](https://unsplash.com/license).
- Phông [Be Vietnam Pro](https://github.com/google/fonts/tree/main/ofl/bevietnampro) được lưu trong `assets/ui/` ở dạng WOFF2. Giấy phép SIL Open Font License nằm trong `OFL.txt`.
- Các tài nguyên này được nạp từ máy. Hai mô hình xử lý ảnh và tìm kiếm vẫn cần được tải ở lần dùng đầu nếu chưa có sẵn.

## Thông tin nhóm

Điền mã nhóm, tên thành viên và đóng góp thực tế trước khi nộp. Bổ sung slide PDF và đường dẫn web công khai hoặc video kèm bản chạy local nếu có trở ngại triển khai. Đóng gói dưới tên `final_group_<ID>.zip`.

| Họ tên | MSSV | Đóng góp thực tế |
|---|---|---|
| … | … | … |
| … | … | … |
| … | … | … |
