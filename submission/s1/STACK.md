# STACK — S1 GPU environment

## Environment measured
- OS: Linux 7.0.0-43-generic
- Python: 3.11.16
- GPU: NVIDIA GeForce RTX 5060 Ti
- NVIDIA driver: 595.99.02
- VRAM: 16311 MiB
- PyTorch: 2.9.1+cu130
- CUDA runtime in PyTorch: 13.0
- cuDNN: 91300
- Compute capability: [12, 0]
- CUDA available: True

## Stack
GPU hardware → NVIDIA driver → CUDA runtime in the PyTorch wheel → cuDNN → PyTorch → torchvision → ResNet-18.

## Technical questions
1. If a PyTorch wheel needs a CUDA runtime newer than the installed driver supports, CUDA initialization or kernel launch can fail with a driver/runtime compatibility error such as `CUDA driver version is insufficient for CUDA runtime version`. Check both driver and wheel runtime.
2. Kaggle Tesla T4 is compute capability 7.5 (`sm_75`). A binary containing only `sm_90` kernels cannot run directly on T4; it may fail with `no kernel image is available for execution on the device`, unless compatible PTX is included.

The environment values above come from `results/env.json` produced in this run on minhphuong. The GPU was shared with a separate training job.
