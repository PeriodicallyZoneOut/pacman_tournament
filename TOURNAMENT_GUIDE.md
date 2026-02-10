# Hướng dẫn chạy tournament

File: `tournament.py` (trong thư mục `pacman/`)

## 1. Chuẩn bị

- Đảm bảo đã cài `numpy` trong môi trường hiện tại.
- Các agent nằm trong `pacman/submissions/<id>/agent.py` với `<id>` là `1`, `2`, ..., `25`.
- Chạy lệnh từ thư mục `pacman/`:

```bash
cd pacman
```

## 2. Tham số chính

Script hỗ trợ các tham số:

- `--id`: ID agent cần đánh giá (bắt buộc), ví dụ: `7`.
- `--role`:
  - `seek`: agent đóng vai **Pacman** (seeker), đấu với tất cả ID còn lại.
  - `hide`: agent đóng vai **Ghost** (hider), đấu với tất cả ID còn lại.
  - `both`: chạy cả hai vai (mặc định nếu không truyền `--role`).
- `--min-id`, `--max-id`: khoảng ID đối thủ, mặc định từ `1` đến `25`.

Các game con đều được cấu hình giống nhau:

```bash
python arena.py --seek <seek-id> --hide <hide-id> \
  --pacman-speed 2 --capture-distance 2 \
  --ghost-obs-radius 5 --pacman-obs-radius 5 --delay 0.1
```

## 3. Ví dụ lệnh

### 3.1. Đánh giá agent 7 chỉ ở vai Pacman (seeker)

```bash
python tournament.py --role seek --id 7
```

### 3.2. Đánh giá agent 7 chỉ ở vai Ghost (hider)

```bash
python tournament.py --role hide --id 7
```

### 3.3. Đánh giá agent 7 cả hai vai (Pacman + Ghost)

```bash
python tournament.py --id 7
# hoặc
python tournament.py --role both --id 7
```

## 4. Ý nghĩa kết quả

Sau khi chạy, script in thống kê:

- `A (Pacman avg steps)`: trung bình số bước của các game **Pacman** (khi agent đóng vai seeker).
- `B (Ghost  avg steps)`: trung bình số bước của các game **Ghost** (khi agent đóng vai hider).
- `A - B`: hiệu giữa hai giá trị trên, dùng để so sánh tương đối sức mạnh Pacman/Ghost.
- Danh sách `Buggy agents`: các ID agent bị lỗi (không load được hoặc game kết thúc chỉ sau 1 bước).

## 5. Tuỳ chọn giới hạn dải ID

Ví dụ chỉ đấu với ID từ 5 đến 15:

```bash
python tournament.py --id 7 --min-id 5 --max-id 15
```