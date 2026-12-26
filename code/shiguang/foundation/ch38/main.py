"""第 2 章命令行入口。

子命令：
  tensor-report  张量 shape/dtype/device 与 NumPy 互转
  batches        Dataset/DataLoader 的批次数与最后一批
  train          五步训练循环（XOR 或两月牙）
  predict        加载 checkpoint 做单点/四点预测
  autograd-check 用第 1 章解析梯度核对 autograd
  save-load      state_dict 一致性 + checkpoint 续训
  mode-demo      train/eval 开关与 no_grad 演示
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import torch
from data import XOR_X, XOR_Y
from dataset import make_loaders
from model import MLP, count_parameters
from reference import backward as ref_backward
from reference import forward as ref_forward
from reference import hand_params
from torch import nn
from torch.utils.data import DataLoader
from train import (
    evaluate,
    fit,
    load_checkpoint,
    predict_proba,
    resolve_device,
    save_checkpoint,
    set_seed,
    train_one_epoch,
)


def _eval_loader(loader: DataLoader) -> DataLoader:
    """用同一个数据集建不打乱的 loader，供 XOR 训练后读数。"""
    batch_size = loader.batch_size or 32
    return DataLoader(loader.dataset, batch_size=batch_size, shuffle=False)


def _load_hand_weights(model: MLP, params: dict[str, np.ndarray]) -> None:
    """把第 1 章的 (in, out) 权重转置后装进 nn.Linear。"""
    with torch.no_grad():
        model.fc1.weight.copy_(torch.as_tensor(params["W1"].T, dtype=model.fc1.weight.dtype))
        model.fc1.bias.copy_(torch.as_tensor(params["b1"], dtype=model.fc1.bias.dtype))
        model.fc2.weight.copy_(torch.as_tensor(params["W2"].T, dtype=model.fc2.weight.dtype))
        model.fc2.bias.copy_(torch.as_tensor(params["b2"], dtype=model.fc2.bias.dtype))


def _relative_error(a: torch.Tensor, b: np.ndarray) -> float:
    """max |a - b| / max(1e-8, |a| + |b|)。"""
    a_np = a.detach().cpu().numpy().astype(float)
    b_np = np.asarray(b, dtype=float)
    denom = np.maximum(1e-8, np.abs(a_np) + np.abs(b_np))
    return float(np.max(np.abs(a_np - b_np) / denom))


def cmd_tensor_report(args: argparse.Namespace) -> None:
    """打印张量的 shape/dtype/device 与 NumPy 共享内存现象。"""
    del args
    device = resolve_device("cpu")
    print(f"torch version: {torch.__version__}")
    print(f"cuda available: {torch.cuda.is_available()}")
    print(f"device (main path): {device}")

    x = torch.tensor(XOR_X, dtype=torch.float32)
    y = torch.tensor(XOR_Y, dtype=torch.float32)
    print(f"X: shape={tuple(x.shape)} dtype={x.dtype} device={x.device}")
    print(f"y: shape={tuple(y.shape)} dtype={y.dtype} device={y.device}")
    print(f"x.reshape(2, 4): {tuple(x.reshape(2, 4).shape)}")
    print(f"x[1]: {x[1].tolist()}")
    print(f"x[:, 1]: {x[:, 1].tolist()}")
    print(f"x + [1.0, 2.0]: {tuple((x + torch.tensor([1.0, 2.0])).shape)}")

    arr = np.array([[1.0, 2.0]], dtype=np.float64)
    shared = torch.from_numpy(arr)
    print(f"from_numpy: dtype={shared.dtype} shares_memory={np.shares_memory(arr, shared.numpy())}")
    arr[0, 0] = 9.0
    print(f"after arr[0, 0] = 9.0, tensor={shared.tolist()}")
    copied = torch.tensor(arr)
    print(
        f"torch.tensor: dtype={copied.dtype} shares_memory={np.shares_memory(arr, copied.numpy())}"
    )


def cmd_batches(args: argparse.Namespace) -> None:
    """打印训练/验证批次数、首末 batch 形状与 epoch/iteration 关系。"""
    train_loader, val_loader = make_loaders(
        args.data,
        batch_size=args.batch_size,
        val_ratio=args.val_ratio,
        seed=args.seed,
    )
    train_batches = list(train_loader)
    print(f"data: {args.data}  train={len(train_loader.dataset)}  batch_size={args.batch_size}")
    print(
        f"train batches={len(train_loader)}  "
        f"first={tuple(train_batches[0][0].shape)}  "
        f"last={tuple(train_batches[-1][0].shape)}"
    )
    print(f"epoch = {len(train_loader)} iterations")

    if val_loader is None:
        print("val: none (XOR 只有 4 个点，不做验证集)")
        return
    val_batches = list(val_loader)
    print(
        f"val={len(val_loader.dataset)}  batches={len(val_loader)}  "
        f"first={tuple(val_batches[0][0].shape)}  "
        f"last={tuple(val_batches[-1][0].shape)}"
    )


def cmd_train(args: argparse.Namespace) -> None:
    """训练模型，打印读数；XOR 要求 4/4，两月牙要求 val acc >= 0.85。"""
    set_seed(args.seed)
    device = resolve_device(args.device)
    train_loader, val_loader = make_loaders(
        args.data,
        batch_size=args.batch_size,
        val_ratio=args.val_ratio,
        seed=args.seed,
    )
    model = MLP(2, args.hidden, 1).to(device)
    loss_fn = nn.BCEWithLogitsLoss()
    optimizer = torch.optim.SGD(model.parameters(), lr=args.lr)
    config = {
        "data": args.data,
        "hidden": args.hidden,
        "batch_size": args.batch_size,
        "lr": args.lr,
        "epochs": args.epochs,
        "seed": args.seed,
        "device": str(device),
    }

    print(
        f"data: {args.data}  n={len(train_loader.dataset)}  "
        f"hidden={args.hidden}  params={count_parameters(model)}  "
        f"batch_size={args.batch_size}  lr={args.lr}  seed={args.seed}  "
        f"device={device}"
    )
    history = fit(
        model,
        train_loader,
        val_loader,
        loss_fn,
        optimizer,
        args.epochs,
        device,
        log_every=args.log_every,
    )

    eval_loader = val_loader if val_loader is not None else _eval_loader(train_loader)
    eval_loss, eval_acc = evaluate(model, eval_loader, loss_fn, device)
    eval_name = "val" if val_loader is not None else "train_eval"
    print(
        f"final: train_loss={history[-1]['train_loss']:.4f}  "
        f"{eval_name}_loss={eval_loss:.4f}  {eval_name}_acc={eval_acc:.3f}"
    )

    if args.checkpoint:
        save_checkpoint(args.checkpoint, model, optimizer, args.epochs, config)
        print(f"checkpoint: {args.checkpoint}")

    if args.data == "xor":
        passed = eval_loss < 0.01 and eval_acc == 1.0
        message = "PASS: loss < 0.01, accuracy 4/4"
        if not passed:
            message = "FAIL: loss >= 0.01 或没有 4/4；换 --seed 再试，检查初始化/学习率"
    else:
        passed = eval_acc >= 0.85
        message = "PASS: val accuracy >= 0.85"
        if not passed:
            message = "FAIL: val accuracy < 0.85；先调 lr/epochs/隐藏单元，不要用 Adam 兜底"
    print(message)
    if not passed:
        raise SystemExit(1)


def cmd_predict(args: argparse.Namespace) -> None:
    """加载 checkpoint，打印 logits/prob/pred。"""
    set_seed(args.seed)
    device = resolve_device(args.device)
    model = MLP(2, args.hidden, 1).to(device)
    checkpoint = load_checkpoint(args.checkpoint, model, map_location=device)
    model.eval()
    print(
        f"checkpoint: {args.checkpoint}  epoch={checkpoint.get('epoch')}  "
        f"config={checkpoint.get('config')}"
    )

    if args.x is not None:
        x = torch.tensor([args.x], dtype=torch.float32)
        labels = None
    else:
        x = torch.tensor(XOR_X, dtype=torch.float32)
        labels = XOR_Y.reshape(-1).astype(int)

    with torch.no_grad():
        logits = model(x.to(device)).cpu()
        probs = torch.sigmoid(logits)
        preds = (probs >= 0.5).int()

    print("x1 x2  logit  p(y=1)  pred" + ("  y" if labels is not None else ""))
    for i in range(len(x)):
        line = (
            f"{x[i, 0]:.1f} {x[i, 1]:.1f}  {logits[i, 0]:.4f}  "
            f"{probs[i, 0]:.4f}  {int(preds[i, 0])}"
        )
        if labels is not None:
            line += f"  {int(labels[i])}"
        print(line)


def cmd_autograd_check(args: argparse.Namespace) -> None:
    """用第 1 章解析梯度核对 autograd；默认单点，--all 四点平均。"""
    set_seed(0)
    model = MLP(2, 2, 1).double()
    params = hand_params()
    _load_hand_weights(model, params)

    if args.all:
        x = torch.tensor(XOR_X, dtype=torch.float64)
        y = torch.tensor(XOR_Y, dtype=torch.float64)
        label = "4 points (mean)"
    else:
        x = torch.tensor([[0.0, 1.0]], dtype=torch.float64)
        y = torch.tensor([[1.0]], dtype=torch.float64)
        label = "single point x=(0,1), y=1"

    model.zero_grad()
    loss_fn = nn.BCEWithLogitsLoss(reduction="mean")
    logits = model(x)
    loss = loss_fn(logits, y)
    loss.backward()

    _, cache = ref_forward(params, x.numpy())
    ref_grads = ref_backward(params, cache, y.numpy())
    report = {
        "W1": _relative_error(model.fc1.weight.grad.T, ref_grads["W1"]),
        "b1": _relative_error(model.fc1.bias.grad, ref_grads["b1"]),
        "W2": _relative_error(model.fc2.weight.grad.T, ref_grads["W2"]),
        "b2": _relative_error(model.fc2.bias.grad, ref_grads["b2"]),
    }

    print(f"autograd-check: {label}")
    print(f"loss = {loss.item():.6f}")
    for key, value in report.items():
        print(f"{key}: max relative error = {value:.2e}")
    worst = max(report.values())
    if worst < 1e-6:
        print(f"PASS: all < 1e-6 (worst {worst:.2e})")
    else:
        print(f"FAIL: worst {worst:.2e} >= 1e-6")
        raise SystemExit(1)


def cmd_save_load(args: argparse.Namespace) -> None:
    """state_dict 保存/加载一致性 + checkpoint 续训。"""
    set_seed(args.seed)
    device = torch.device("cpu")
    train_loader, _ = make_loaders("xor", batch_size=4, seed=args.seed)
    loss_fn = nn.BCEWithLogitsLoss()
    x = torch.tensor(XOR_X, dtype=torch.float32)
    check_loader = _eval_loader(train_loader)
    before_acc = 0.0
    used_seed = args.seed
    # 不同平台/版本的初始化可能让单次训练停在 2/4；最多换两个相邻 seed 重试。
    for attempt in range(3):
        used_seed = args.seed + attempt
        set_seed(used_seed)
        model = MLP(2, args.hidden, 1).to(device)
        # 用 numpy 的旧 RandomState 重设初始权重：同 seed 在不同平台/CPU 上更一致。
        rng = np.random.RandomState(used_seed)
        with torch.no_grad():
            for param in model.parameters():
                limit = 1.0 / np.sqrt(param.shape[1] if param.dim() >= 2 else param.shape[0])
                values = rng.uniform(-limit, limit, size=tuple(param.shape)).astype(np.float32)
                param.copy_(torch.from_numpy(values))
        optimizer = torch.optim.SGD(model.parameters(), lr=args.lr)
        fit(
            model,
            train_loader,
            None,
            loss_fn,
            optimizer,
            args.epochs,
            device,
            log_every=0,
        )
        before_loss, before_acc = evaluate(model, check_loader, loss_fn, device)
        if before_acc == 1.0:
            break
    if before_acc != 1.0:
        print(
            f"FAIL: save-load 的 XOR 模型未到 4/4（before_acc={before_acc:.3f}，"
            f"试过 seed {args.seed}–{args.seed + 2}），"
            "不保存 checkpoint；先加 epochs 或换 seed"
        )
        raise SystemExit(1)
    before = predict_proba(model, x, device)
    artifacts = Path(args.artifacts)
    artifacts.mkdir(parents=True, exist_ok=True)

    state_path = artifacts / "xor_state.pt"
    torch.save(model.state_dict(), state_path)
    fresh = MLP(2, args.hidden, 1).to(device)
    fresh.load_state_dict(torch.load(state_path, map_location=device, weights_only=True))
    fresh.eval()
    after = predict_proba(fresh, x, device)
    max_diff = float((before - after).abs().max().item())
    print(f"state_dict: {state_path}  max_abs_diff={max_diff:.2e}")
    if max_diff > 1e-7:
        print("FAIL: 加载前后预测不一致")
        raise SystemExit(1)

    checkpoint_path = artifacts / "xor_checkpoint.pt"
    config = {
        "data": "xor",
        "hidden": args.hidden,
        "batch_size": 4,
        "lr": args.lr,
        "epochs": args.epochs,
        "seed": used_seed,
        "device": str(device),
    }
    save_checkpoint(checkpoint_path, model, optimizer, args.epochs, config)

    resumed = MLP(2, args.hidden, 1).to(device)
    resumed_opt = torch.optim.SGD(resumed.parameters(), lr=args.lr)
    checkpoint = load_checkpoint(checkpoint_path, resumed, resumed_opt, map_location=device)
    print(
        f"checkpoint: {checkpoint_path}  epoch={checkpoint.get('epoch')}  "
        f"config={checkpoint.get('config')}"
    )
    after_loss, after_acc = evaluate(resumed, check_loader, loss_fn, device)
    print(
        f"resume check: before_loss={before_loss:.6f} after_loss={after_loss:.6f}  "
        f"before_acc={before_acc:.3f} after_acc={after_acc:.3f}"
    )
    if abs(before_loss - after_loss) > 1e-7 or abs(before_acc - after_acc) > 1e-7:
        print("FAIL: 加载前后 evaluate 读数不一致")
        raise SystemExit(1)
    resume_loss = train_one_epoch(resumed, train_loader, loss_fn, resumed_opt, device)
    print(f"resume one epoch: train_loss={resume_loss:.4f}")
    print("PASS: state_dict 一致；checkpoint 可续训")


def cmd_mode_demo(args: argparse.Namespace) -> None:
    """只演示 train/eval 开关与 no_grad；Dropout 原理不在本章展开。"""
    set_seed(args.seed)
    model = MLP(2, 8, 1, dropout=0.5)
    x = torch.tensor(XOR_X, dtype=torch.float32)

    model.train()
    train_1 = model(x)
    train_2 = model(x)
    train_diff = float((train_1 - train_2).abs().max().item())

    model.eval()
    eval_1 = model(x)
    eval_2 = model(x)
    eval_diff = float((eval_1 - eval_2).abs().max().item())

    print(f"train mode: two forwards max_abs_diff={train_diff:.6f}")
    print(f"eval mode:  two forwards max_abs_diff={eval_diff:.6f}")

    x_grad = torch.tensor([[0.0, 1.0]], dtype=torch.float32, requires_grad=True)
    model.eval()
    out = model(x_grad)
    out.sum().backward()
    print(f"eval + backward: x.grad is not None = {x_grad.grad is not None}")

    with torch.no_grad():
        out = model(x_grad)
    print(f"no_grad: out.requires_grad = {out.requires_grad}")

    if train_diff > 0.0 and eval_diff == 0.0:
        print("PASS: train 模式有随机性，eval 模式固定；eval 不关梯度")
    else:
        print("FAIL: train/eval 开关读数不符合预期")
        raise SystemExit(1)


def _add_common_data_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--data", choices=["xor", "moons"], default="xor")
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--val-ratio", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=7)


def build_parser() -> argparse.ArgumentParser:
    """构造命令行参数。"""
    parser = argparse.ArgumentParser(description="第 2 章：PyTorch 入门")
    sub = parser.add_subparsers(dest="command", required=True)

    tensor_p = sub.add_parser("tensor-report", help="张量 shape/dtype/device 读数")
    tensor_p.set_defaults(func=cmd_tensor_report)

    batches_p = sub.add_parser("batches", help="Dataset/DataLoader 批次数")
    _add_common_data_args(batches_p)
    batches_p.set_defaults(func=cmd_batches)

    train_p = sub.add_parser("train", help="训练两层 MLP")
    _add_common_data_args(train_p)
    train_p.add_argument("--epochs", type=int, default=4000)
    train_p.add_argument("--lr", type=float, default=0.5)
    train_p.add_argument("--hidden", type=int, default=8)
    train_p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="cpu")
    train_p.add_argument("--checkpoint", type=Path, default=None)
    train_p.add_argument("--log-every", type=int, default=100)
    train_p.set_defaults(func=cmd_train)

    predict_p = sub.add_parser("predict", help="加载 checkpoint 做预测")
    predict_p.add_argument("--checkpoint", type=Path, required=True)
    predict_p.add_argument("--hidden", type=int, default=8)
    predict_p.add_argument("--x", nargs=2, type=float, default=None)
    predict_p.add_argument("--seed", type=int, default=7)
    predict_p.add_argument("--device", choices=["auto", "cpu", "cuda"], default="cpu")
    predict_p.set_defaults(func=cmd_predict)

    check_p = sub.add_parser("autograd-check", help="autograd 与第 1 章手推对照")
    check_p.add_argument("--all", action="store_true", help="四点平均")
    check_p.set_defaults(func=cmd_autograd_check)

    save_p = sub.add_parser("save-load", help="state_dict 与 checkpoint 演示")
    save_p.add_argument("--epochs", type=int, default=4000)
    save_p.add_argument("--lr", type=float, default=0.5)
    save_p.add_argument("--hidden", type=int, default=8)
    save_p.add_argument("--seed", type=int, default=7)
    save_p.add_argument("--artifacts", type=Path, default=Path("artifacts"))
    save_p.set_defaults(func=cmd_save_load)

    mode_p = sub.add_parser("mode-demo", help="train/eval 与 no_grad 开关")
    mode_p.add_argument("--seed", type=int, default=0)
    mode_p.set_defaults(func=cmd_mode_demo)
    return parser


def main() -> None:
    """入口。"""
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
