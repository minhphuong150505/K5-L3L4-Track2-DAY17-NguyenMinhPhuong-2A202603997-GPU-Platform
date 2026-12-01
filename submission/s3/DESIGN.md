# VulnPilot — kiến trúc scale 100× (bản thiết kế có giả định)

> Phân biệt bằng chứng và giả định: S1/S2 là số đo của lab; peak RPS, capacity mỗi replica và giá GPU dưới đây là giả định lập kế hoạch cho VulnPilot, chưa phải production telemetry hoặc benchmark model VulnPilot.

## 1. Ứng dụng và tải
VulnPilot nhận webhook/push từ Git provider, checkout repository trong sandbox, chạy SAST/SCA, tổng hợp finding, dùng LLM đề xuất remediation, chạy unit/integration tests và tạo Pull Request để developer review. Hệ thống không tự merge patch.

- Người dùng mục tiêu: khoảng 100 developer trong nhiều nhóm.
- Peak load giả định: **4.00 request/s**; peak/average **4.00×**; peak window **2.0 giờ/ngày**.
- SLO mục tiêu: p95 **2000 ms** cho API nhận job/tra cứu trạng thái; thời gian scan/remediation là async job và có SLO riêng theo job class.
- Giả định cần xác minh: số repository hoạt động, số push/người/ngày, kích thước repository, tỉ lệ job cần LLM và burst khi CI chạy đồng loạt. Kịch bản thay thế: nếu webhook burst tăng 3×, queue và worker pool phải hấp thụ backlog thay vì làm API đồng bộ chờ.

## 2. Nút thắt và bằng chứng
- S1 trên GPU thực tế: **6028.53 img/s**, p95 **2.653 ms**, cold start **0.313 s**. Đây là ResNet-18/CIFAR-10, chỉ chứng minh được stack GPU và quy trình đo; không được dùng `img/s` làm capacity của LLM VulnPilot.
- S2 queue autoscaler: p95 wait **2.00 s**, worker-seconds **795**, cost **800.60**; CPU policy p95 wait **208.00 s**, worker-seconds **293**, cost **47995.40**.
- Phân loại tầng: API/webhook là IO-bound; static analysis và dependency extraction chủ yếu CPU/IO-bound; LLM remediation GPU-bound. Số đo S2 là mô hình IO worker của lab, dùng để giải thích queue-based scaling chứ không phải capacity production của VulnPilot.

## 3. Sizing: hai tầng trở lên, Little's Law và cold-start headroom
Công thức: `replicas = ceil(lambda × load_share / (X × utilization))`; `L = lambda × W`; `headroom = lambda × T_cold`.

| Tier | λ tier (req/s) | X (req/s/replica) | Utilization | Peak replicas | W (s) | L = λW | Cold start (s) | λ × T_cold |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| VulnPilot API Gateway | 4.00 | 25.00 | 0.65 | 1 | 0.05 | 0.20 | 3.0 | 12.00 |
| VulnPilot Static Analysis Workers | 3.00 | 1.20 | 0.65 | 4 | 8.00 | 24.00 | 10.0 | 30.00 |
| VulnPilot LLM Remediation Inference | 1.00 | 0.80 | 0.65 | 2 | 1.50 | 1.50 | 30.0 | 30.00 |

Các giá trị X là **capacity giả định để sizing**, không lấy từ benchmark S1. Trước production cần benchmark scanner trên repository đại diện và benchmark model LLM với context/concurrency mục tiêu.

### VRAM cho LLM
Chọn một code model cỡ 7B ở dạng 4-bit làm phương án thử nghiệm ban đầu. Riêng weights có cận xấp xỉ `7e9 parameters × 0.5 byte ≈ 3.5 GB`, chưa tính metadata quantization, CUDA/runtime buffers và KV cache. KV cache tăng theo số layer, số KV heads, head dimension, context tokens, bytes/value và số sequence đồng thời; công thức tổng quát:
`KV bytes ≈ 2 × layers × kv_heads × head_dim × context_tokens × bytes_per_value × concurrent_sequences`.
T4 16 GB là cấu hình giả định trong thiết kế; phải profile model cụ thể trước khi chốt batch/concurrency, không suy ra khả năng fit chỉ từ số tham số.

## 4. Kiến trúc và autoscaling
Luồng xử lý:
1. API Gateway xác thực webhook, kiểm tra chữ ký, áp dụng idempotency key và trả `202 Accepted`.
2. Durable queue lưu scan job; metadata và trạng thái lưu trong database/object storage.
3. CPU Static Analysis workers checkout repo trong sandbox, chạy SAST/SCA, chuẩn hóa findings và tạo context giới hạn.
4. LLM Remediation GPU workers đọc remediation queue, tạo patch/diff và giải thích finding.
5. Patch Validation workers chạy tests trong sandbox; chỉ tạo PR để người dùng review, không auto-merge.
6. Observability theo dõi queue depth, oldest-job-age, p95 latency, worker Ready, GPU memory, OOM và patch validation failure.

API scale theo CPU/concurrency; scanner và LLM scale theo queue depth + oldest-job-age, không chỉ CPU. Worker mới chỉ nhận job sau khi model đã load xong và readiness probe trả thành công. Dùng Deployment cho API/worker phục vụ liên tục; dùng Job cho scan/replay dài hạn nếu workload batch phù hợp.

## 5. GPU và chia sẻ tài nguyên
- Phương án khởi đầu: **NVIDIA T4**, một GPU/LLM replica, dedicated để p95 dễ dự đoán.
- Nếu nhiều team dùng chung cluster, đặt ResourceQuota/LimitRange và Kueue LocalQueue/ClusterQueue để giới hạn GPU quota theo team, priority theo SLA và admission theo capacity.
- Không bật time-slicing mặc định cho remediation latency-sensitive; chỉ cân nhắc khi workload nhỏ, chấp nhận interference. Dùng MPS nếu đã kiểm chứng workload tương thích; lựa chọn sharing phải dựa trên isolation/performance benchmark.
- Xác nhận giá, loại GPU, VRAM và model trước khi triển khai; T4 là cấu hình giả định chứ không phải cam kết production.

## 6. Kubernetes manifests
Ba file trong `manifests/`:
- `deployment.yaml`: GPU inference deployment, resource request/limit nguyên số GPU, startup/readiness/liveness probes.
- `service.yaml`: ClusterIP nội bộ.
- `autoscaler.yaml`: HPA theo external metric `vulnpilot_pending_remediations`; cần cài adapter xuất metric từ queue và chỉnh `maxReplicas` theo quota thật.
`/readyz` phải chỉ trả thành công sau khi weights đã load, warmup xong và worker thực sự nhận request được. Image hiện là placeholder, cần thay bằng image đã build/scan.

## 7. Failure modes riêng của VulnPilot
1. **Static-analysis backlog:** detect `queue_depth`, `oldest_job_age`, `scan_duration_p95`; respond scale CPU worker, giới hạn concurrency theo repo và ưu tiên job theo SLA.
2. **LLM OOM/context overflow:** detect GPU memory, OOM count, prompt token count và inference p95; respond chunk theo module, giới hạn context/concurrency, quantize hoặc dùng model nhỏ hơn.
3. **Git provider 403/429/webhook duplicate:** detect API status, retry count và idempotency conflict; respond exponential backoff+jitter, idempotency key và dead-letter queue.
4. **Patch regression:** detect test failure, post-fix scan finding và rollback count; respond sandbox test, human approval, không auto-merge và rollback patch.

## 8. Chi phí và phương án rẻ hơn
- GPU-hour price giả định: **$0.35**.
- GPU-hours/day ở mức tối thiểu: **24.00**; peak-day estimate: **26.00**.
- GPU-only estimate: **$0.0843/1,000 requests** theo giả định request/day ở trên. Chưa bao gồm CPU workers, database, queue, object storage, egress, observability, license và support.
- Phương án rẻ hơn: giữ API + static scanner trên CPU; đưa remediation vào queue batch/on-demand, scale GPU về 0 hoặc 1 khi idle và dùng model nhỏ/quantized. Đánh đổi: cold start dài hơn, p95 remediation cao hơn và có thể giảm chất lượng patch; cần SLO async riêng.
