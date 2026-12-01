# Báo cáo cá nhân · Lab 17

> Các ô "**Học viên tự viết**" là phần báo cáo bắt buộc tự trình bày theo [RULES.md](../../RULES.md). Điền trước khi nộp LMS rồi xóa dòng nhắc.

## 1. Thông tin học viên

- Họ và tên: NguyenMinhPhuong
- MSSV: 2A202603997
- Lớp: K5 — L3/L4 — Track 2.
- Email: **Học viên tự điền** email dùng cho lớp.
- Link repo bài nộp: https://github.com/minhphuong150505/K5-L3L4-Track2-DAY17-NguyenMinhPhuong-2A202603997-GPU-Platform
- Ngày học Day17 theo lịch lớp: **Học viên tự điền** theo lịch lớp trên LMS.
- Ngày chạy phép đo: 01/12/2026 (GMT+7).
- Môi trường S1 và laptop S2: S1 dùng RTX 5060 Ti trên `minhphuong`, chạy song song với một job huấn luyện khác. S2 dùng CPU multiprocessing trên cùng máy. [Môi trường S1](../../results/env.json) · [Môi trường S2](../../results/local.json)
- Nguồn S1: số đo GPU của mình (RTX 5060 Ti), không dùng fixture dự phòng. Lý do chọn: **Học viên tự viết.**

## 2. Tóm tắt cách làm

**Học viên tự viết:** đường đi từ profile GPU đến cách chạy song song, policy scale và thiết kế ứng dụng; checkpoint đã và chưa hoàn thành; giới hạn bằng chứng.

## 3. Kết quả và bằng chứng

### S1 — GPU

- GPU: NVIDIA GeForce RTX 5060 Ti; PyTorch 2.9.1+cu130; CUDA runtime 13.0.
- Baseline: train 1124.97 img/s; infer 2905.09 img/s; p95 1.733 ms. [bench_baseline](../../results/s1/bench_baseline.json)
- Các lượt tối ưu: [workers2](../../results/s1/bench_workers2.json) · [infer_batch64](../../results/s1/bench_infer_batch64.json) · [deferred_loss_sync](../../results/s1/bench_deferred_loss_sync.json) · [infer_batch8](../../results/s1/bench_infer_batch8.json) · [amp_infer_fp16](../../results/s1/bench_amp_infer_fp16.json) · [channels_last_infer](../../results/s1/bench_channels_last_infer.json) · [infer_batch128](../../results/s1/bench_infer_batch128.json) · [infer_batch4](../../results/s1/bench_infer_batch4.json)
- Tag được export: `infer_batch64`; train 1126.40 img/s; infer 6028.53 img/s; p95 2.653 ms; agreement 1.0000. [Kết quả export](../../results/s1.json)
- Profile: data wait 2.177 ms, transfer + compute 13.791 ms. Bản tóm tắt đã lưu, lần xuất trace thô gặp lỗi vì thư mục đầu ra chưa tồn tại. [Profile baseline](../../results/s1/profile_baseline_summary.json)
- Phân tích: [STACK](../../submission/s1/STACK.md) · [OPTIMISE](../../submission/s1/OPTIMISE.md)
- Thay đổi không giúp ích, giải thích bằng số của mình: **Học viên tự viết.**

### S2 — Cụm worker

- Dự đoán đã commit trước matrix. [Dự đoán ban đầu](../../submission/s2/predictions.yaml) · [Commit 66bdf88](https://github.com/minhphuong150505/K5-L3L4-Track2-DAY17-NguyenMinhPhuong-2A202603997-GPU-Platform/commit/66bdf88)
- Matrix: 12/12 ô thành công với 4 workers. [Code kiểm tra spawn](../../lab/s2/demo_spawn.py) · [Matrix](../../results/s2/matrix.json)
- Shard: 6000/6000 parcels xử lý đúng một lần, missing 0, duplicates 0, imbalance 1.031. [Số đo shard](../../results/s2/shard.json)
- Scaling và Amdahl. [Đường scaling W1](../../results/s2/scale_w1_processes.json) · [FINDINGS](../../submission/s2/FINDINGS.md)
- Autoscaling. [Policy CPU](../../results/s2/autoscale_cpu_sim.json) · [Policy queue](../../results/s2/autoscale_queue_sim.json) · [Kết quả export](../../results/s2.json)

### S3 — Thiết kế scale (VulnPilot)

- Ứng dụng: quét lockfile npm và PyPI, xếp hạng rủi ro, dùng LLM để viết giải thích kèm nguồn và tạo ticket Jira sau khi Manager duyệt.
- Tải, capacity và giá GPU theo giờ là **giả định thiết kế**. [Bảng sizing](../../submission/s3/design.yaml)
- S1 ResNet-18/CIFAR-10 là bằng chứng hạ tầng GPU, không đại diện capacity LLM.
- Tám câu hỏi được trả lời ở mục 1–8 của [DESIGN.md](../../submission/s3/DESIGN.md).
- Manifest cho phương án tự host LLM: [Deployment](../../submission/s3/manifests/deployment.yaml) · [Service](../../submission/s3/manifests/service.yaml) · [HPA](../../submission/s3/manifests/autoscaler.yaml)

## 4. Quyết định kỹ thuật

**Học viên tự viết:** các quyết định có tác động đến kết quả, kèm số liệu và commit; một con số bảo vệ được trong vấn đáp (nguồn, đơn vị, thay đổi khi điều kiện đầu vào đổi).

Ghi chú ôn vấn đáp (có từ bản trước, học viên cần tự kiểm và diễn đạt lại):

- W1 Python thuần bị GIL hạn chế threads; processes có interpreter/GIL riêng nhưng có overhead.
- W2 `hashlib` chạy trong C và giải phóng GIL với buffer lớn nên threads có thể cải thiện throughput.
- W3 là IO-bound; threads/async chồng lấp thời gian chờ, async giới hạn concurrency bằng semaphore.
- Queue autoscaling dùng backlog và thời gian chờ để phản ứng với tải IO-bound; CPU utilization có thể thấp khi worker đang chờ.
- Amdahl: `s` là phần tuần tự; khi tăng worker, phần tuần tự và overhead giới hạn speedup.

## 5. Khó khăn và cách xử lý

**Học viên tự viết:** lỗi thực tế, dấu hiệu, cách xử lý, kết quả kiểm lại (ví dụ lần xuất trace profiler bị lỗi ở mục S1, `matrix_before_fixes.json` ở S2).

## 6. Tự đánh giá

- Kiểm lại ngày 01/12/2026: `status` 14/14, `s3 check` 22/22, `grade` công khai 65/67 (thiếu 2 điểm ở train speed-up 1.08×). FROZEN: 15/15 file khớp SHA256. [Kết quả chấm công khai](../../results/score_public.json) · [Notebook đã chạy](../../notebooks/lab17-gpu-platform.ipynb)
- `grade` là public self-check với ngưỡng GPU chưa hiệu chuẩn, không phải điểm chính thức; còn 33 điểm TA và vấn đáp.
- Công cụ AI:
  - ChatGPT: hỗ trợ chạy notebook qua SSH, theo dõi phép đo, rà repo và chỉnh dữ kiện cùng đường dẫn. Các lệnh lab ghi số đo. Bản phân tích ban đầu do notebook tự sinh và cần học viên tự kiểm chứng.
  - Claude Code: chạy lại `status`, `s3 check`, `grade`, kiểm SHA256 FROZEN, đối chiếu số trong OPTIMISE với raw benchmark và sắp lại cấu trúc báo cáo này theo mẫu. Không tạo số đo, không viết phân tích.
- Phần học viên tự kiểm chứng: **Học viên tự viết.**

## 7. Tài liệu tham khảo

- Dữ liệu S1 từ bộ CIFAR-10 của Alex Krizhevsky. [Nguồn CIFAR-10](https://www.cs.toronto.edu/~kriz/cifar.html)
- Mô tả luồng nghiệp vụ và giới hạn một worker từ tài liệu P-011. [Kiến trúc VulnPilot](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/ARCHITECTURE.md) · [ADR APScheduler](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/adr/0004-single-worker-apscheduler.md)
