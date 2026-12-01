# OPTIMISE — benchmark evidence

Bảng được tạo từ các file JSON benchmark trên minhphuong khi GPU chạy song song với một job huấn luyện khác.

| Tag | Valid | Train img/s | Infer img/s | p95 ms | Cold s | Agreement | Loss tail |
|---|---:|---:|---:|---:|---:|---:|---:|
| amp_infer_fp16 | True | 1125.65 | 3070.11 | 1.485 | 0.439 | 0.9995 | 1.88230 |
| baseline | True | 1124.97 | 2905.09 | 1.733 | 0.305 | 1.0000 | 1.90491 |
| channels_last_infer | True | 1125.54 | 2879.33 | 1.810 | 0.317 | 1.0000 | 1.90183 |
| deferred_loss_sync | True | 1131.43 | 2925.78 | 1.745 | 0.306 | 1.0000 | 1.87550 |
| infer_batch128 | True | 1126.02 | 6026.60 | 7.660 | 0.321 | 0.9995 | 1.87436 |
| infer_batch4 | True | 1217.81 | 773.83 | 2.546 | 0.252 | 0.9995 | 1.87108 |
| infer_batch64 | True | 1126.40 | 6028.53 | 2.653 | 0.313 | 1.0000 | 1.92122 |
| infer_batch8 | True | 1125.20 | 1502.99 | 2.260 | 0.305 | 1.0000 | 1.92258 |
| workers2 | True | 1122.92 | 2638.65 | 2.767 | 0.348 | 1.0000 | 1.84751 |

## Profile baseline
- Data wait: **2.177 ms**; transfer + compute: **13.791 ms**.
- Tỷ trọng data wait: **13.6%**; compute/transfer: **86.4%**.
- Bottleneck quan sát từ hai số đo: **device transfer + compute dominates the measured step**.

## Lựa chọn tag
- Tag được export: `infer_batch64`.
- Inference throughput: 6028.53 img/s so với baseline 2905.09 img/s (2.08x).
- p95: 2.653 ms; cold start: 0.313 s; agreement: 1.0000.

## Thay đổi không có lợi nhất theo inference throughput
- `infer_batch4` có inference throughput 773.83 img/s so với baseline 2905.09 img/s; p95 tăng từ 1.733 ms lên 2.546 ms.
- Đây là bằng chứng rằng tăng worker/batch hoặc đổi layout không đảm bảo nhanh hơn: overhead CPU, giới hạn tài nguyên và trade-off batch-latency có thể triệt tiêu lợi ích.

## Diễn giải kỹ thuật
- `loss.item()` trong mỗi training step có thể buộc CPU chờ GPU; trì hoãn việc lấy scalar giúp giảm đồng bộ.
- Batch lớn có thể tăng throughput nhưng p95 latency mỗi batch cũng có thể tăng.
- `num_workers` lớn hơn chỉ hữu ích khi CPU có đủ core và data loading là bottleneck.
- Đọc `profile_baseline_summary.json` và từng raw benchmark để kiểm tra các kết luận trên.
