"""复现第 38 章坑 1：模型在 cuda、输入在 cpu 时的 device mismatch。"""

from __future__ import annotations

import torch
from model import MLP


def main() -> int:
    if not torch.cuda.is_available():
        print("skip: CUDA 不可用（本脚本只在有 GPU 的机器上复现 device mismatch）")
        return 0
    model = MLP(2, 8, 1).to("cuda")
    x = torch.tensor([[0.0, 0.0], [1.0, 1.0]], device="cpu")
    print(f"model_device={next(model.parameters()).device} x_device={x.device}")
    try:
        model(x)
    except RuntimeError as exc:
        message = str(exc).replace("\n", " ")
        print(f"RuntimeError: {message}")
        ok = "same device" in message or "cpu" in message
        print(f"device mismatch reproduced: {ok}")
        return 0 if ok else 1
    print("NO_ERROR: 没有复现 device mismatch")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
