# Báo cáo cá nhân — LAB 17

## 1. Thông tin
- Họ tên: NguyenMinhPhuong
- MSSV: 2A202603997
- Lớp: K5 — L3/L4 — Track 2.
- Ngày học Day17: theo lịch lớp/LMS.
- Email: chưa được cung cấp trong cấu hình notebook.
- Repository: https://github.com/minhphuong150505/K5-L3L4-Track2-DAY17-NguyenMinhPhuong-2A202603997-GPU-Platform
- Môi trường: RTX 5060 Ti trên minhphuong + CPU multiprocessing. GPU chạy song song với một job huấn luyện khác.
- Công cụ AI: ChatGPT hỗ trợ giải thích lỗi, gợi ý triển khai và tạo notebook tự động hóa; kết quả benchmark được tạo bởi lệnh của lab trên minhphuong.

## 2. Bằng chứng S1 — GPU
- GPU: NVIDIA GeForce RTX 5060 Ti; PyTorch 2.9.1+cu130; CUDA runtime 13.0.
- Baseline: train 1124.97 img/s; infer 2905.09 img/s; p95 1.733 ms.
- Tag được export: `infer_batch64`; train 1126.40 img/s; infer 6028.53 img/s; p95 2.653 ms; agreement 1.0000.
- Profile: data wait 2.177 ms; transfer+compute 13.791 ms.
- Chi tiết: `submission/s1/STACK.md`, `OPTIMISE.md`, `results/s1.json`, `results/s1/`.

## 3. Bằng chứng S2 — parallel cluster
- Matrix: 12/12 ô thành công với 4 workers.
- Shard: 6000/6000 parcels xử lý đúng một lần; missing 0; duplicates 0; imbalance 1.031.
- Scaling: `results/s2/scale_w1_processes.json`; Amdahl và bảng prediction-vs-measurement: `submission/s2/FINDINGS.md`.
- Autoscale CPU/Queue: `results/s2/autoscale_cpu_sim.json`, `autoscale_queue_sim.json`; tổng hợp `results/s2.json`.

## 4. Bằng chứng S3 — VulnPilot
- Ứng dụng: quét repository, phân tích lỗ hổng, đề xuất patch và xác minh trong sandbox.
- Tải/capacity/GPU-hour price trong `submission/s3/design.yaml` là **giả định thiết kế**, không phải telemetry hoặc benchmark production.
- S1 ResNet-18/CIFAR-10 là bằng chứng hạ tầng GPU, không đại diện capacity LLM.
- Thiết kế: `submission/s3/DESIGN.md`; manifests: `submission/s3/manifests/`.

## 5. Diễn giải kỹ thuật cần nắm khi vấn đáp
- W1 Python thuần bị GIL hạn chế threads; processes có interpreter/GIL riêng nhưng có overhead.
- W2 `hashlib` chạy trong C và giải phóng GIL với buffer lớn nên threads có thể cải thiện throughput.
- W3 là IO-bound; threads/async chồng lấp thời gian chờ, async giới hạn concurrency bằng semaphore.
- Queue autoscaling dùng backlog và thời gian chờ để phản ứng với tải IO-bound; CPU utilization có thể thấp khi worker đang chờ.
- Amdahl: `s` là phần tuần tự; khi tăng worker, phần tuần tự và overhead giới hạn speedup.

## 6. Tự đánh giá
- Đọc `python run.py status`, `python run.py s3 check` và `python run.py grade` trong output notebook.
- `grade` là public self-check, không phải điểm chính thức; rubric còn có phần TA và vấn đáp.
- Trước khi nộp, kiểm tra lại assumptions VulnPilot, image placeholder, metric adapter, readiness endpoint và các file kết quả.
