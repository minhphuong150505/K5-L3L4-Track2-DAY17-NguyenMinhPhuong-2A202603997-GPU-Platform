# VulnPilot — kiến trúc scale 100× (bản thiết kế có giả định)

> Phân biệt bằng chứng và giả định: S1/S2 là số đo của lab; peak RPS, capacity mỗi replica và giá GPU dưới đây là giả định lập kế hoạch cho VulnPilot, chưa phải production telemetry hoặc benchmark model VulnPilot.

## 1. Ứng dụng và tải
VulnPilot quét lockfile npm và PyPI theo lịch hoặc theo yêu cầu. Code xếp hạng rủi ro, LLM viết giải thích kèm nguồn, và finding được Manager duyệt sẽ thành ticket Jira. [Kiến trúc P-011](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/ARCHITECTURE.md)

- Người dùng mục tiêu: từ một người dùng local lên khoảng 100 người dùng, gồm Admin, Manager và Dev.
- Peak load giả định: **4.00 request/s**; peak/average **4.00×**; peak window **2.0 giờ/ngày**.
- SLO mục tiêu: p95 **2000 ms** cho API nhận job/tra cứu trạng thái; quét và giải thích là job bất đồng bộ với SLO riêng.
- Giả định cần xác minh: số repository hoạt động, tần suất và độ dồn lịch quét, kích thước lockfile và số finding cần giải thích.

## 2. Nút thắt và bằng chứng
- S1 trên GPU thực tế: **6028.53 img/s**, p95 **2.653 ms**, cold start **0.313 s**. Đây là ResNet-18/CIFAR-10, chỉ chứng minh được stack GPU và quy trình đo; không được dùng `img/s` làm capacity của LLM VulnPilot.
- S2 queue autoscaler: p95 wait **2.00 s**, worker-seconds **795**, cost **800.60**; CPU policy p95 wait **208.00 s**, worker-seconds **293**, cost **47995.40**.
- FastAPI chủ yếu chờ I/O PostgreSQL. Worker quét dùng CPU để phân tích lockfile và chờ GitHub khi đọc dữ liệu. LLM tự host dùng GPU để sinh giải thích. Số đo S2 minh họa cách chọn tín hiệu scale cho worker có nhiều I/O.

## 3. Sizing: hai tầng trở lên, Little's Law và cold-start headroom
Công thức: `replicas = ceil(lambda × load_share / (X × utilization))`; `L = lambda × W`; `headroom = lambda × T_cold`.

| Tier | λ tier (req hoặc job/s) | X (req hoặc job/s/replica) | Utilization | Peak replicas | W (s) | L = λW | Cold start (s) | λ × T_cold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| VulnPilot API Gateway | 4.00 | 25.00 | 0.65 | 1 | 0.05 | 0.20 | 3.0 | 12.00 |
| VulnPilot Dependency Scan Workers | 3.00 | 1.20 | 0.65 | 4 | 8.00 | 24.00 | 10.0 | 30.00 |
| VulnPilot LLM Explanation Inference | 1.00 | 0.80 | 0.65 | 2 | 1.50 | 1.50 | 30.0 | 30.00 |

Tải API tính bằng request/s. Tải hai tầng nền tính bằng job/s, với hệ số quy đổi giả định 0,75 job quét và 0,25 job giải thích trên mỗi API request. Các giá trị X là **capacity giả định để sizing**, không lấy từ benchmark S1. Trước production cần benchmark scanner trên repository đại diện và benchmark model LLM với context/concurrency mục tiêu.

### VRAM cho LLM
Chọn một model cỡ 7B ở dạng 4-bit làm phương án thử nghiệm ban đầu. Riêng weights có cận xấp xỉ `7e9 parameters × 0.5 byte ≈ 3.5 GB`, chưa tính metadata quantization, CUDA/runtime buffers và KV cache. KV cache tăng theo số layer, số KV heads, head dimension, context tokens, bytes/value và số sequence đồng thời; công thức tổng quát:
`KV bytes ≈ 2 × layers × kv_heads × head_dim × context_tokens × bytes_per_value × concurrent_sequences`.
T4 16 GB là cấu hình giả định trong thiết kế; phải profile model cụ thể trước khi chốt batch/concurrency, không suy ra khả năng fit chỉ từ số tham số.

## 4. Kiến trúc và autoscaling
Luồng đề xuất ở quy mô 100×:

```mermaid
flowchart LR
    Web["Web / FastAPI"] --> DB["PostgreSQL / job queue"]
    Scheduler["APScheduler · 1 replica"] --> DB
    DB --> Scan["Scan workers · CPU"]
    Scan --> DB
    DB --> Explain["Explanation workers · GPU tự host"]
    Explain --> DB
    Web --> Review["Manager duyệt finding"]
    Review --> DB
    DB --> Ticket["Ticket worker"]
    Ticket --> Jira["Jira"]
```

P-011 hiện gộp lịch chạy và xử lý vào một worker APScheduler. Trong phương án mở rộng, một scheduler ghi job vào PostgreSQL. Các worker nhận job bằng khóa trong PostgreSQL và dùng khóa định danh duy nhất cho từng lượt chạy để tránh lặp khi retry. [ADR về worker](https://github.com/AI20K-Build-Phase-Cohort-5/P-011/blob/23b98965c78bfc48def61e7fe7b01d10b4dd5eb2/docs/adr/0004-single-worker-apscheduler.md)

API scale theo CPU và số request đang xử lý. Worker quét và giải thích scale theo độ dài hàng đợi. Tuổi job cũ nhất dùng để cảnh báo vi phạm SLO. GPU worker nhận job sau khi nạp model và qua readiness probe. API và worker chạy liên tục dưới dạng Deployment.

## 5. GPU và chia sẻ tài nguyên
- Phương án khởi đầu: **NVIDIA T4**, một GPU/LLM replica, dedicated để p95 dễ dự đoán.
- Nếu nhiều team dùng chung cluster, đặt ResourceQuota/LimitRange và Kueue LocalQueue/ClusterQueue để giới hạn GPU quota theo team, priority theo SLA và admission theo capacity.
- Không bật time-slicing mặc định cho tác vụ giải thích nhạy với độ trễ; chỉ cân nhắc khi workload nhỏ, chấp nhận interference. Dùng MPS nếu đã kiểm chứng workload tương thích; lựa chọn sharing phải dựa trên isolation/performance benchmark.
- Xác nhận giá, loại GPU, VRAM và model trước khi triển khai; T4 là cấu hình giả định chứ không phải cam kết production.

## 6. Kubernetes manifests
Ba file trong `manifests/`:
- `deployment.yaml`: GPU inference deployment, resource request/limit nguyên số GPU, startup/readiness/liveness probes.
- `service.yaml`: ClusterIP nội bộ.
- `autoscaler.yaml`: HPA theo external metric `vulnpilot_pending_explanations`; cần cài adapter xuất metric từ queue và chỉnh `maxReplicas` theo quota thật.
`/readyz` phải chỉ trả thành công sau khi weights đã load, warmup xong và worker thực sự nhận request được. Đây là manifest thiết kế cho phương án tự host. Image là placeholder, cần thay bằng image serving thực tế trước khi triển khai.

## 7. Failure modes riêng của VulnPilot
1. **Dồn lịch quét:** theo dõi độ dài hàng đợi, tuổi job cũ nhất và p95 thời gian quét. Tăng CPU worker và giới hạn concurrency theo repo.
2. **LLM hết VRAM hoặc vượt context:** theo dõi VRAM, số lần OOM, token đầu vào và p95. Giới hạn số bằng chứng và concurrency hoặc dùng model nhỏ hơn.
3. **GitHub trả 403/429:** theo dõi mã trạng thái, quota và số retry. Tôn trọng Retry-After, backoff có jitter và báo Admin nếu thiếu quyền đọc.
4. **Jira timeout sau khi đã tạo ticket:** theo dõi finding đã duyệt còn thiếu ticket key và số lần retry. Đối soát theo mã finding trước khi thử lại.

## 8. Chi phí và phương án rẻ hơn
- GPU-hour price giả định: **$0.35**.
- GPU-hours/day ở mức tối thiểu: **24**. Ngày có peak 2 giờ cần **26 GPU-giờ** (1 × 22 + 2 × 2), tương đương **$9,10/ngày**.
- Tải trung bình cả ngày là 1 request/s, tương đương 86.400 request/ngày. Với 2 giờ peak ở 4 request/s, 22 giờ còn lại trung bình khoảng 0,73 request/s.
- Chi phí GPU: `9,10 / 86.400 × 1.000` ≈ **$0,1053/1.000 request**. Chi phí CPU, cơ sở dữ liệu, mạng và giám sát tính riêng.
- Phương án rẻ hơn: giữ API + static scanner trên CPU; đưa job giải thích vào queue batch/on-demand, scale GPU về 0 hoặc 1 khi idle và dùng model nhỏ/quantized. Đánh đổi: cold start dài hơn, p95 của job giải thích cao hơn và model nhỏ có thể giảm chất lượng giải thích; cần SLO async riêng.
