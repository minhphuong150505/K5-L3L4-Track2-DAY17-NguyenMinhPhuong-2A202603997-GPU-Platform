# FINDINGS — số liệu thực nghiệm S2

Các giá trị đo được được đọc từ `results/s2/matrix.json`, `scale_w1_processes.json` và hai file autoscale.

## 1. Dự đoán và kết quả

| Workload | Mode | Dự đoán | Đo được | Thời gian (s) | Nhận xét |
|---|---|---:|---:|---:|---|
| W1 | threads | 1.00x | 0.96x | 1.162 | gần dự đoán |
| W1 | processes | 3.00x | 2.96x | 0.377 | gần dự đoán |
| W1 | async | 1.00x | 0.98x | 1.137 | gần dự đoán |
| W2 | threads | 2.50x | 3.90x | 0.301 | thực tế nhanh hơn dự đoán |
| W2 | processes | 2.40x | 3.28x | 0.358 | thực tế nhanh hơn dự đoán |
| W2 | async | 1.00x | 1.00x | 1.171 | gần dự đoán |
| W3 | threads | 3.50x | 3.98x | 1.465 | thực tế nhanh hơn dự đoán |
| W3 | processes | 3.00x | 3.81x | 1.528 | thực tế nhanh hơn dự đoán |
| W3 | async | 3.80x | 3.98x | 1.463 | gần dự đoán |

## 2. Amdahl — W1 processes
| Workers | Thời gian (s) | Speedup | Hiệu suất |
|---:|---:|---:|---:|
| 1 | 1.249 | 1.00x | 100.0% |
| 2 | 0.665 | 1.88x | 93.9% |
| 4 | 0.370 | 3.37x | 84.3% |
| 8 | 0.299 | 4.18x | 52.3% |
- Ước lượng phần tuần tự `s` (median từ các n > 1): **0.0649**.
- Giới hạn speedup lý thuyết theo Amdahl: **15.41x**.
- `s` biểu diễn phần công việc không được song song hóa; khi số process tăng, phần tuần tự và overhead tạo/giao việc sẽ giới hạn lợi ích.

## 3. CPU policy và Queue policy

| Metric | CPU | Queue |
|---|---:|---:|
| p95 wait (s) | 208.00 | 2.00 |
| worker-seconds | 293 | 795 |
| cost | 47995.40 | 800.60 |
- Chênh lệch cost Queue/CPU: **0.02x**; chênh lệch p95 wait: **-206.00s**.
- W1 là Python thuần nên GIL hạn chế threads; W2 chạy hashing trong C và giải phóng GIL cho buffer lớn; W3 chờ IO nên threads/async có thể chồng lấp thời gian chờ.
- CPU policy có thể không scale đủ cho workload IO-bound vì worker chờ socket/network trong khi CPU utilization thấp; queue depth/oldest-job-age phản ánh áp lực công việc trực tiếp hơn.
- Queue policy đổi thêm worker-seconds để giảm backlog/p95 wait; cần đánh giá cả cost và SLO, không chỉ số worker.
