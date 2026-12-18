"""Command line entry point for chapter 21 (diffusion intuition)."""

from __future__ import annotations

import argparse
import logging
import shutil
from pathlib import Path

import torch

from classify import train_classifier
from config import ARTIFACTS_DIR, DATA_DIR, EVAL, PER_COMBO, RESULTS_DIR, SEEDS, TRAIN
from cost import run_cost
from data import load_image, make_dataset
from diffusion import generate, make_schedule, q_sample, save_grid
from evaluate import eval_split
from prompt import condition_indices, parse_prompt
from train import load_model, train_diffusion

LOGGER = logging.getLogger("ch21")


def _run_dirs(run_name: str | None) -> tuple[Path, Path]:
    """Return (artifacts_dir, results_dir); ``l1`` keeps its own namespace."""
    if not run_name:
        return ARTIFACTS_DIR, RESULTS_DIR
    return ARTIFACTS_DIR / run_name, RESULTS_DIR / run_name


def _prompts(text: str | None) -> list[str]:
    if not text:
        return ["红色的包，白色背景"]
    return [item.strip() for item in text.split(";") if item.strip()]


def _save_samples(
    model: torch.nn.Module,
    schedule: dict[str, torch.Tensor],
    prompts: list[str],
    n: int,
    steps: int,
    cfg_scale: float,
    seed: int,
    sampler: str,
    path: Path,
    title: str,
) -> None:
    chunks = []
    titles = []
    for prompt in prompts:
        condition = condition_indices(parse_prompt(prompt))
        images = generate(
            model,
            condition,
            n=n,
            steps=steps,
            cfg_scale=cfg_scale,
            seed=seed,
            schedule=schedule,
            sampler=sampler,
        )
        chunks.append(images)
        titles.extend([prompt] * n)
    save_grid(torch.cat(chunks, dim=0), path, titles=titles, ncols=min(4, n), title=title)
    LOGGER.info("wrote %s", path)


def cmd_data(args: argparse.Namespace) -> None:
    summary = make_dataset(DATA_DIR, per_combo=args.per_combo)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(DATA_DIR / "summary.json", RESULTS_DIR / "summary.json")
    LOGGER.info(
        "combos=%s images=%s splits=%s",
        summary["combos"],
        summary["images"],
        summary["splits"],
    )


def cmd_train(args: argparse.Namespace) -> None:
    run_name = args.run_name or ("l1" if args.all_null else None)
    out_dir, results_dir = _run_dirs(run_name)
    summary = train_diffusion(
        DATA_DIR,
        seed=args.seed,
        epochs=args.epochs,
        cond_dropout=args.cond_dropout,
        all_null=args.all_null,
        max_steps=args.max_steps,
        out_dir=out_dir,
        results_dir=results_dir,
    )
    LOGGER.info(
        "seed=%s steps=%s val_loss=%.6f",
        summary["seed"],
        summary["steps"],
        summary["val_loss"],
    )


def cmd_classify(args: argparse.Namespace) -> None:
    report = train_classifier(DATA_DIR, seed=args.seed, epochs=args.epochs)
    LOGGER.info("classifier val joint=%.4f", report["joint_accuracy"])


def cmd_sample(args: argparse.Namespace) -> None:
    artifacts_dir, results_dir = _run_dirs(args.run_name)
    model_path = artifacts_dir / "model.pt"
    if not model_path.exists():
        hint = (
            f"python main.py train --all-null --run-name {args.run_name}"
            if args.run_name
            else "python main.py train --seed 2103"
        )
        raise FileNotFoundError(f"missing checkpoint: {model_path}; run: {hint}")
    model, checkpoint = load_model(model_path, allow_all_null=bool(args.run_name))
    schedule = make_schedule(**checkpoint["diffusion"])
    images = generate(
        model,
        None,
        n=args.n,
        steps=args.steps,
        cfg_scale=1.0,
        seed=args.seed,
        schedule=schedule,
        sampler=args.sampler,
    )
    path = results_dir / "samples" / "unconditional.png"
    save_grid(images, path, ncols=min(4, args.n), title="无条件采样")
    LOGGER.info("wrote %s", path)


def cmd_forward(args: argparse.Namespace) -> None:
    from data import load_images

    rows = load_images(DATA_DIR)
    row = rows[0]
    image = load_image(DATA_DIR / row["path"])
    x0 = torch.from_numpy(image).permute(2, 0, 1).float() / 127.5 - 1.0
    x0 = x0[None]
    schedule = make_schedule()
    generator = torch.Generator().manual_seed(args.seed)
    noise = torch.randn(x0.shape, generator=generator)
    timesteps = [0, 50, 100, 150, len(schedule["betas"]) - 1]
    images = torch.cat(
        [q_sample(x0, torch.tensor([timestep]), noise, schedule) for timestep in timesteps],
        dim=0,
    )
    path = RESULTS_DIR / "samples" / "forward.png"
    save_grid(
        images,
        path,
        titles=[f"t={timestep}" for timestep in timesteps],
        ncols=5,
        title=f"前向加噪：{row['category']}/{row['color']}/{row['background']}",
    )
    LOGGER.info("wrote %s", path)


def cmd_cond(args: argparse.Namespace) -> None:
    model, checkpoint = load_model(ARTIFACTS_DIR / "model.pt")
    schedule = make_schedule(**checkpoint["diffusion"])
    _save_samples(
        model,
        schedule,
        _prompts(args.prompt),
        n=args.n,
        steps=args.steps,
        cfg_scale=args.cfg,
        seed=args.seed,
        sampler=args.sampler,
        path=RESULTS_DIR / "samples" / "conditional.png",
        title="条件采样",
    )


def cmd_cfg(args: argparse.Namespace) -> None:
    model, checkpoint = load_model(ARTIFACTS_DIR / "model.pt")
    schedule = make_schedule(**checkpoint["diffusion"])
    prompt = _prompts(args.prompt)[0]
    condition = condition_indices(parse_prompt(prompt))
    scales = [float(item.strip()) for item in args.scales.split(",") if item.strip()]
    chunks = []
    titles = []
    for scale in scales:
        images = generate(
            model,
            condition,
            n=args.n,
            steps=args.steps,
            cfg_scale=scale,
            seed=args.seed,
            schedule=schedule,
            sampler=args.sampler,
        )
        chunks.append(images)
        titles.extend([f"s={scale:g}"] * args.n)
    path = RESULTS_DIR / "samples" / "cfg.png"
    save_grid(torch.cat(chunks, dim=0), path, titles=titles, ncols=min(4, args.n), title=prompt)
    LOGGER.info("wrote %s", path)


def cmd_eval(args: argparse.Namespace) -> None:
    payload = eval_split(
        DATA_DIR,
        split=args.split,
        n=args.n,
        steps=args.steps,
        cfg_scale=args.cfg,
        seed=args.seed,
        sampler=args.sampler,
    )
    LOGGER.info("aggregate=%s", payload["aggregate"])


def cmd_cost(args: argparse.Namespace) -> None:
    steps = [int(item.strip()) for item in args.steps.split(",") if item.strip()]
    payload = run_cost(steps_list=steps, n=args.n, seed=args.seed, sampler=args.sampler)
    LOGGER.info("peak_rss_mb=%s rows=%s", payload["peak_rss_mb"], payload["rows"])


def cmd_all(args: argparse.Namespace) -> None:
    smoke_data = DATA_DIR / "smoke"
    smoke_artifacts = ARTIFACTS_DIR / "smoke"
    smoke_results = RESULTS_DIR / "smoke"
    summary = make_dataset(smoke_data, per_combo=args.per_combo or 8)
    LOGGER.info("smoke data images=%s", summary["images"])
    train_diffusion(
        smoke_data,
        seed=SEEDS["train"][0],
        epochs=1,
        max_steps=20,
        out_dir=smoke_artifacts,
        results_dir=smoke_results,
    )
    train_classifier(
        smoke_data,
        seed=SEEDS["classifier"],
        epochs=1,
        out_dir=smoke_artifacts,
        results_dir=smoke_results,
    )
    model, checkpoint = load_model(smoke_artifacts / "model.pt")
    schedule = make_schedule(**checkpoint["diffusion"])
    _save_samples(
        model,
        schedule,
        ["红色的包，白色背景"],
        n=2,
        steps=20,
        cfg_scale=1.0,
        seed=SEEDS["sample"],
        sampler="ddim",
        path=smoke_results / "conditional.png",
        title="smoke",
    )
    eval_split(
        smoke_data,
        split="val",
        n=2,
        steps=20,
        cfg_scale=1.0,
        seed=SEEDS["eval"],
        sampler="ddim",
        model_path=smoke_artifacts / "model.pt",
        classifier_path=smoke_artifacts / "classifier.pt",
        results_dir=smoke_results,
    )
    run_cost(
        steps_list=[20],
        n=2,
        seed=SEEDS["sample"],
        model_path=smoke_artifacts / "model.pt",
        results_dir=smoke_results,
    )
    LOGGER.info("smoke artifacts under %s and %s", smoke_artifacts, smoke_results)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Chapter 21 diffusion experiment")
    sub = parser.add_subparsers(dest="command", required=True)

    data = sub.add_parser("data", help="generate the synthetic 32x32 dataset")
    data.add_argument("--per-combo", type=int, default=PER_COMBO)
    data.set_defaults(func=cmd_data)

    train = sub.add_parser("train", help="train the conditional denoiser")
    train.add_argument("--seed", type=int, default=SEEDS["train"][0])
    train.add_argument("--epochs", type=int, default=TRAIN["epochs"])
    train.add_argument("--cond-dropout", type=float, default=0.1)
    train.add_argument("--all-null", action="store_true", help="L1: train all-null conditions")
    train.add_argument("--run-name", type=str, default=None, help="namespace, e.g. l1")
    train.add_argument("--max-steps", type=int, default=None)
    train.set_defaults(func=cmd_train)

    classify = sub.add_parser("classify", help="train the proxy attribute classifier")
    classify.add_argument("--seed", type=int, default=SEEDS["classifier"])
    classify.add_argument("--epochs", type=int, default=30)
    classify.set_defaults(func=cmd_classify)

    sample = sub.add_parser("sample", help="unconditional sampling")
    sample.add_argument("--n", type=int, default=16)
    sample.add_argument("--steps", type=int, default=200)
    sample.add_argument("--seed", type=int, default=SEEDS["sample"])
    sample.add_argument("--sampler", choices=["ddpm", "ddim"], default="ddpm")
    sample.add_argument("--run-name", type=str, default=None, help="namespace, e.g. l1")
    sample.set_defaults(func=cmd_sample)

    forward = sub.add_parser("forward", help="save a forward-noising strip")
    forward.add_argument("--seed", type=int, default=SEEDS["gen"])
    forward.set_defaults(func=cmd_forward)

    cond = sub.add_parser("cond", help="conditional sampling")
    cond.add_argument("--prompt", type=str, default=None, help="prompts separated by ';'")
    cond.add_argument("--n", type=int, default=16)
    cond.add_argument("--steps", type=int, default=200)
    cond.add_argument("--cfg", type=float, default=1.0)
    cond.add_argument("--seed", type=int, default=SEEDS["sample"])
    cond.add_argument("--sampler", choices=["ddpm", "ddim"], default="ddpm")
    cond.set_defaults(func=cmd_cond)

    cfg = sub.add_parser("cfg", help="CFG scale sweep")
    cfg.add_argument("--prompt", type=str, default="红色的包，白色背景")
    cfg.add_argument("--scales", type=str, default="0,1,3,5,7,10")
    cfg.add_argument("--n", type=int, default=4)
    cfg.add_argument("--steps", type=int, default=200)
    cfg.add_argument("--seed", type=int, default=SEEDS["sample"])
    cfg.add_argument("--sampler", choices=["ddpm", "ddim"], default="ddpm")
    cfg.set_defaults(func=cmd_cfg)

    evaluation = sub.add_parser("eval", help="proxy evaluation")
    evaluation.add_argument("--split", choices=["val", "test"], default="val")
    evaluation.add_argument("--n", type=int, default=EVAL["samples_per_prompt"])
    evaluation.add_argument("--steps", type=int, default=200)
    evaluation.add_argument("--cfg", type=float, default=1.0)
    evaluation.add_argument("--seed", type=int, default=SEEDS["eval"])
    evaluation.add_argument("--sampler", choices=["ddpm", "ddim"], default="ddpm")
    evaluation.set_defaults(func=cmd_eval)

    cost = sub.add_parser("cost", help="sampling seconds and memory")
    cost.add_argument("--steps", type=str, default="200")
    cost.add_argument("--n", type=int, default=EVAL["samples_per_prompt"])
    cost.add_argument("--seed", type=int, default=SEEDS["sample"])
    cost.add_argument("--sampler", choices=["auto", "ddpm", "ddim"], default="auto")
    cost.set_defaults(func=cmd_cost)

    smoke = sub.add_parser("all", help="smoke pipeline")
    smoke.add_argument("--smoke", action="store_true")
    smoke.add_argument("--per-combo", type=int, default=8)
    smoke.set_defaults(func=cmd_all)

    return parser


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = build_parser()
    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
