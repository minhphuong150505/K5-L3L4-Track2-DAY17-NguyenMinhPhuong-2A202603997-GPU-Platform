# Báo cáo cá nhân — LAB 17

## 1. Thông tin
- Họ tên: NguyenMinhPhuong
- MSSV: 2A202603997
- Lớp: K5 — L3/L4 — Track 2.
- Ngày học Day17: cần đối chiếu lịch lớp trên LMS.
- Email: cần điền email dùng cho lớp.
- Ngày chạy phép đo: 01/12/2026 (GMT+7).
- Repository: https://github.com/minhphuong150505/K5-L3L4-Track2-DAY17-NguyenMinhPhuong-2A202603997-GPU-Platform
- Môi trường: S1 dùng RTX 5060 Ti trên `minhphuong`, chạy song song với một job huấn luyện khác. S2 dùng CPU multiprocessing trên cùng máy. [Môi trường S1](../../results/env.json) · [Môi trường S2](../../results/local.json)
- Công cụ AI: ChatGPT hỗ trợ chạy notebook qua SSH, theo dõi phép đo, rà repo và chỉnh dữ kiện cùng đường dẫn. Các lệnh lab ghi số đo. Bản phân tích ban đầu do notebook tự sinh và cần học viên tự kiểm chứng.

## 2. Bằng chứng S1 — GPU
- GPU: NVIDIA GeForce RTX 5060 Ti; PyTorch 2.9.1+cu130; CUDA runtime 13.0.
- Baseline: train 1124.97 img/s; infer 2905.09 img/s; p95 1.733 ms.
- Tag được export: `infer_batch64`; train 1126.40 img/s; infer 6028.53 img/s; p95 2.653 ms; agreement 1.0000.
- Profile: data wait 2.177 ms, transfer + compute 13.791 ms. Bản tóm tắt đã lưu, lần xuất trace thô gặp lỗi vì thư mục đầu ra chưa tồn tại. [Profile baseline](../../results/s1/profile_baseline_summary.json)
- Bằng chứng S1. [STACK](../../submission/s1/STACK.md) · [OPTIMISE](../../submission/s1/OPTIMISE.md) · [Baseline](../../results/s1/bench_baseline.json) · [Lượt infer_batch64](../../results/s1/bench_infer_batch64.json) · [Kết quả export](../../results/s1.json)

## 3. Bằng chứng S2 — parallel cluster
- Dự đoán đã commit trước matrix. [Dự đoán ban đầu](../../submission/s2/predictions.yaml) · [Commit 66bdf88](https://github.com/minhphuong150505/K5-L3L4-Track2-DAY17-NguyenMinhPhuong-2A202603997-GPU-Platform/commit/66bdf88)
- Matrix: 12/12 ô thành công với 4 workers. [Code kiểm tra spawn](../../lab/s2/demo_spawn.py) · [Matrix](../../results/s2/matrix.json)
- Shard: 6000/6000 parcels xử lý đúng một lần, missing 0, duplicates 0, imbalance 1.031. [Số đo shard](../../results/s2/shard.json)
- Scaling và Amdahl. [Đường scaling W1](../../results/s2/scale_w1_processes.json) · [FINDINGS](../../submission/s2/FINDINGS.md)
- Autoscaling. [Policy CPU](../../results/s2/autoscale_cpu_sim.json) · [Policy queue](../../results/s2/autoscale_queue_sim.json) · [Kết quả export](../../results/s2.json)

## 4. Bằng chứng S3 — VulnPilot
- Ứng dụng: quét lockfile npm và PyPI, xếp hạng rủi ro, dùng LLM để viết giải thích kèm nguồn và tạo ticket Jira sau khi Manager duyệt.
- Tải, capacity và giá GPU theo giờ là **giả định thiết kế**. [Bảng sizing](../../submission/s3/design.yaml)
- S1 ResNet-18/CIFAR-10 là bằng chứng hạ tầng GPU, không đại diện capacity LLM.
- Thiết kế và manifest cho phương án tự host LLM. [Sơ đồ và thiết kế](../../submission/s3/DESIGN.md) · [Deployment](../../submission/s3/manifests/deployment.yaml) · [Service](../../submission/s3/manifests/service.yaml) · [HPA](../../submission/s3/manifests/autoscaler.yaml)

## 5. Diễn giải kỹ thuật cần nắm khi vấn đáp
- W1 Python thuần bị GIL hạn chế threads; processes có interpreter/GIL riêng nhưng có overhead.
- W2 `hashlib` chạy trong C và giải phóng GIL với buffer lớn nên threads có thể cải thiện throughput.
- W3 là IO-bound; threads/async chồng lấp thời gian chờ, async giới hạn concurrency bằng semaphore.
- Queue autoscaling dùng backlog và thời gian chờ để phản ứng với tải IO-bound; CPU utilization có thể thấp khi worker đang chờ.
- Amdahl: `s` là phần tuần tự; khi tăng worker, phần tuần tự và overhead giới hạn speedup.

## 6. Tự đánh giá
- `status` đạt 14/14, `s3 check` đạt 22/22 và `grade` công khai đạt 65/67. [Kết quả chấm công khai](../../results/score_public.json) · [Notebook đã chạy](../../notebooks/lab17-gpu-platform.ipynb)
- `grade` là public self-check, không phải điểm chính thức; rubric còn có phần TA và vấn đáp.

## 7. Tài liệu tham khảo

- Dữ liệu S1 từ bộ CIFAR-10 của Alex Krizhevsky. [Nguồn CIFAR-10](https://www.cs.toronto.edu/~kriz/cifar.html)
- Mô tả luồng nghiệp vụ và giới hạn một worker từ tài liệu P-011. [Kiến trúc VulnPilot](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/ARCHITECTURE.md) · [ADR APScheduler](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/adr/0004-single-worker-apscheduler.md)
