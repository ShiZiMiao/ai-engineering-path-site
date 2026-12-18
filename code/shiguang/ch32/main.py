"""第 32 章命令行入口。

先跑 `data` / `demo_kmeans` / `elbow`，再选 k；`kmeans`/`profile`/`anomaly`
都要求显式 `--k`，避免把 4 当成标准答案。
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from sklearn.metrics import silhouette_score

from anomaly import (
    distance_to_nearest,
    evaluate_injected,
    flag_top_share,
    isolation_flags,
    reconstruction_flags,
    review_table,
    top_k_with_truth,
)
from compare import raw_vs_scaled
from data import (
    FEATURE_COLUMNS,
    N_INJECTED,
    N_NORMAL_EXTREME,
    N_USERS,
    demo_kmeans,
    generate_users,
)
from evaluate import k_curve, seed_stability, subsample_stability
from features import scaled_matrix
from kmeans import (
    assign_labels,
    fit_kmeans,
    inertia,
    kmeanspp_init,
    update_centers,
)
from pca import pca_sklearn, pca_via_svd, top_loadings
from profile import format_profile, profile_with_top
from report import build_report, write_report
from tsne import fit_tsne, save_tsne_plot, tsne_variants


def _load():
    df, truth = generate_users()
    x_scaled, scaler = scaled_matrix(df)
    return df, truth, x_scaled, scaler


def cmd_data(_args: argparse.Namespace) -> None:
    df, truth = generate_users()
    print(df.shape)
    print(
        f"injected: {int(truth['is_injected_outlier'].sum())}; "
        f"normal extremes: {int(truth['is_normal_extreme'].sum())}"
    )
    print(df[list(FEATURE_COLUMNS)].describe().round(2).to_string())
    print()
    print(df.head(3).to_string(index=False))


def cmd_demo_kmeans(_args: argparse.Namespace) -> None:
    demo = demo_kmeans()
    labels, _ = assign_labels(demo.points, demo.centers_init)
    centers = update_centers(demo.points, labels, k=2)
    labels2, _ = assign_labels(demo.points, centers)
    print("points:")
    print(demo.points)
    print("centers_init:")
    print(demo.centers_init)
    print(f"labels: {' '.join(str(int(v)) for v in labels)}")
    print("centers_after:")
    print(np.round(centers, 3))
    print(f"inertia: {inertia(demo.points, centers, labels):.3f}")
    print(f"labels_after: {' '.join(str(int(v)) for v in labels2)}")


def cmd_kmeans(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    result = fit_kmeans(x_scaled, args.k, seed=args.seed)
    sizes = np.bincount(result.labels, minlength=args.k)
    print(f"k: {args.k}")
    print(f"inertia: {result.inertia:.3f}")
    print(f"n_iter: {result.n_iter}")
    print(f"silhouette: {silhouette_score(x_scaled, result.labels):.3f}")
    print("cluster_sizes: " + " ".join(str(int(v)) for v in sizes))
    print("centers (z-score space):")
    print(np.round(result.centers, 2))


def cmd_raw_vs_scaled(args: argparse.Namespace) -> None:
    df, _truth = generate_users()
    table = raw_vs_scaled(df, k=args.k, seed=args.seed)
    print(table.round(3).to_string(index=False))


def cmd_elbow(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    curve = k_curve(x_scaled, ks=range(args.kmin, args.kmax + 1), seed=args.seed)
    print(curve.round(3).to_string(index=False))
    best = curve.loc[curve["silhouette"].idxmax()]
    print(f"best_silhouette: k={int(best['k'])}")
    print("提示：最高轮廓系数只是一个信号；还要看 ARI 稳定性与业务可命名性。")


def cmd_stability(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    result = seed_stability(x_scaled, args.k, seeds=(args.seed, args.seed + 1, args.seed + 2))
    print(f"k: {args.k}")
    print(f"mean_ari: {result.mean_ari:.3f}")
    print(f"min_ari: {result.min_ari:.3f}")
    print(f"max_ari: {result.max_ari:.3f}")
    boot = subsample_stability(
        x_scaled,
        args.k,
        seed=args.seed,
        n_boot=args.n_boot,
    )
    print(f"subsample_ari_mean: {boot.mean():.3f}")
    print(f"subsample_ari_min: {boot.min():.3f}")


def cmd_pca(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    ours = pca_via_svd(x_scaled, n_components=args.components)
    model, _scores = pca_sklearn(x_scaled, n_components=args.components)
    print("explained_variance_ratio (SVD):")
    print(np.round(ours.explained_variance_ratio, 3))
    print("explained_variance_ratio (sklearn):")
    print(np.round(model.explained_variance_ratio_, 3))
    print("top loadings:")
    for line in top_loadings(ours.loadings, list(FEATURE_COLUMNS)):
        print("  " + line)
    diff = np.abs(np.abs(ours.loadings) - np.abs(model.components_)).max()
    print(f"sklearn_max_abs_loading_diff: {diff:.4f}")


def cmd_tsne(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    idx = np.arange(len(x_scaled))
    x_work = x_scaled
    if args.subset is not None:
        if not 0 < args.subset <= len(x_scaled):
            raise SystemExit("--subset 必须在 1 到样本数之间")
        rng = np.random.default_rng(args.seed)
        idx = rng.choice(len(x_scaled), size=args.subset, replace=False)
        x_work = x_scaled[idx]
        print(f"subset: {args.subset}（随机抽样，只用于看图）")

    if args.variants and args.subset is not None and args.subset <= 30:
        raise SystemExit("--variants 的 perplexity 到 30，--subset 至少 31")

    labels = None
    if args.k is not None:
        labels = fit_kmeans(x_scaled, args.k, seed=args.seed).labels[idx]

    suffix = f"_n{args.subset}" if args.subset is not None else ""

    if args.variants:
        variants = tsne_variants(x_work)
        for name, emb in variants.items():
            print(
                f"{name}: shape={emb.shape}  x_range=({emb[:, 0].min():.1f}, {emb[:, 0].max():.1f})"
            )
            if args.plot:
                path = save_tsne_plot(
                    emb,
                    labels,
                    Path("exports") / f"tsne_{name}{suffix}.png",
                    title=name,
                )
                print(f"plot: {path}")
        print("提示：不同 seed 的团块位置会变；只比较邻域是否稳定，不比较簇间距离。")
        return

    emb = fit_tsne(x_work, perplexity=args.perplexity, seed=args.seed)
    print(f"shape: {emb.shape}")
    print(f"perplexity: {args.perplexity}  seed: {args.seed}")
    print(f"x_range: ({emb[:, 0].min():.2f}, {emb[:, 0].max():.2f})")
    print(f"y_range: ({emb[:, 1].min():.2f}, {emb[:, 1].max():.2f})")
    print("提示：t-SNE 只用于看邻域团块；不要读簇间距离/簇大小，不用于选 k。")

    if args.plot:
        path = save_tsne_plot(
            emb,
            labels,
            Path("exports") / f"tsne_p{args.perplexity:g}_s{args.seed}{suffix}.png",
            title=f"t-SNE perplexity={args.perplexity:g} seed={args.seed}",
        )
        print(f"plot: {path}（PNG，可用图片查看器打开）")


def cmd_profile(args: argparse.Namespace) -> None:
    df, _truth, x_scaled, _scaler = _load()
    result = fit_kmeans(x_scaled, args.k, seed=args.seed)
    table = profile_with_top(df, result.labels)
    print(format_profile(table))


def cmd_anomaly(args: argparse.Namespace) -> None:
    df, truth, x_scaled, _scaler = _load()
    result = fit_kmeans(x_scaled, args.k, seed=args.seed)
    scores = distance_to_nearest(x_scaled, result.centers)
    flags = flag_top_share(scores, share=args.share)
    check = evaluate_injected(flags, truth)
    print(f"k: {args.k}  share: {args.share:.0%}  flagged: {check.n_flagged}")
    print(
        f"injected_check: TP={check.tp} FP={check.fp} FN={check.fn} "
        f"precision={check.precision:.3f} recall={check.recall:.3f}"
    )
    print("注意：这是 in-sample 构造检查，不是泛化指标；3 个正常极端不算注入异常。")
    print("注意：KMeans 在全量（含注入异常）上拟合；异常可能自成一簇，距离法会漏报。")
    print()
    print("复核清单（不含隐藏标签）：")
    print(
        review_table(df, scores, flags, top=args.top).to_string(
            index=False, float_format=lambda v: f"{v:.3f}"
        )
    )
    print()
    print("教学检查（含隐藏标签，只给正文/报告）：")
    print(
        top_k_with_truth(df, scores, truth, top=args.top).to_string(
            index=False, float_format=lambda v: f"{v:.3f}"
        )
    )


def cmd_compare(args: argparse.Namespace) -> None:
    df, _truth = generate_users()
    table = raw_vs_scaled(df, k=args.k, seed=args.seed)
    print(table.round(3).to_string(index=False))
    print()
    _df, _truth, x_scaled, _scaler = _load()
    curve = k_curve(x_scaled, ks=range(2, 9), seed=args.seed)
    best = curve.loc[curve["silhouette"].idxmax()]
    print(f"best_silhouette: k={int(best['k'])}  value={best['silhouette']:.3f}")
    print("对照协议：同一 600 行、同一 seed；不标准化时 gmv 的量纲会主导距离。")


def cmd_report(args: argparse.Namespace) -> None:
    df, truth = generate_users()
    text = build_report(df, truth, k=args.k, seed=args.seed, share=args.share)
    print(text)
    if args.write:
        path = write_report(text)
        print(f"written: {path}")


def cmd_kmeanspp(args: argparse.Namespace) -> None:
    _df, _truth, x_scaled, _scaler = _load()
    rng = np.random.default_rng(args.seed)
    centers = kmeanspp_init(x_scaled, args.k, rng)
    labels, _ = assign_labels(x_scaled, centers)
    for _ in range(100):
        new_centers = update_centers(x_scaled, labels, args.k, old_centers=centers)
        if np.allclose(new_centers, centers, atol=1e-8, rtol=0):
            centers = new_centers
            break
        centers = new_centers
        labels, _ = assign_labels(x_scaled, centers)
    labels, _ = assign_labels(x_scaled, centers)
    print(f"kmeanspp inertia: {inertia(x_scaled, centers, labels):.3f}")
    print(f"random-init inertia: {fit_kmeans(x_scaled, args.k, seed=args.seed).inertia:.3f}")
    print("提示：单次对照不是结论；要看多 seed 的分布。")


def cmd_recon_anomaly(args: argparse.Namespace) -> None:
    _df, truth, x_scaled, _scaler = _load()
    flags, _scores = reconstruction_flags(x_scaled, n_components=args.components, share=args.share)
    check = evaluate_injected(flags, truth)
    print(f"method: PCA reconstruction error  components={args.components}")
    print(
        f"injected_check: TP={check.tp} FP={check.fp} FN={check.fn} "
        f"precision={check.precision:.3f} recall={check.recall:.3f}"
    )
    print("注意：in-sample 构造检查；重构误差偏向方差大的方向，不是因果。")


def cmd_isolation(args: argparse.Namespace) -> None:
    _df, truth, x_scaled, _scaler = _load()
    flags, _scores = isolation_flags(
        x_scaled,
        contamination=args.share,
        seed=args.seed,
    )
    check = evaluate_injected(flags, truth)
    print(f"method: IsolationForest  contamination={args.share}")
    print(
        f"injected_check: TP={check.tp} FP={check.fp} FN={check.fn} "
        f"precision={check.precision:.3f} recall={check.recall:.3f}"
    )
    print("注意：contamination 是假设，不是真实污染率；in-sample 检查，不是泛化指标。")


def cmd_check(_args: argparse.Namespace) -> None:
    df, truth = generate_users()
    x_scaled, _scaler = scaled_matrix(df)
    assert len(df) == N_USERS
    assert df["user_id"].is_unique
    assert list(df.columns) == ["user_id", *FEATURE_COLUMNS]
    assert not df.isna().any().any()
    assert int(truth["is_injected_outlier"].sum()) == N_INJECTED
    assert int(truth["is_normal_extreme"].sum()) == N_NORMAL_EXTREME
    assert np.allclose(x_scaled.mean(axis=0), 0.0, atol=1e-9)
    assert np.allclose(x_scaled.std(axis=0, ddof=0), 1.0, atol=1e-9)
    assert np.isfinite(x_scaled).all()

    demo = demo_kmeans()
    labels, _ = assign_labels(demo.points, demo.centers_init)
    centers = update_centers(demo.points, labels, k=2)
    assert abs(inertia(demo.points, centers, labels) - 2.6666667) < 1e-6

    result = fit_kmeans(x_scaled, 3, seed=2032)
    assert len(result.labels) == len(df)
    assert result.inertia > 0

    ours = pca_via_svd(x_scaled, n_components=2)
    assert ours.scores.shape == (len(df), 2)
    assert 0 < ours.explained_variance_ratio.sum() <= 1.0 + 1e-9

    scores = distance_to_nearest(x_scaled, result.centers)
    flags = flag_top_share(scores, share=0.02)
    assert flags.sum() == max(1, int(round(len(df) * 0.02)))
    print("check: ok")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="第 32 章 无监督学习")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("data", help="打印生成口径与字段表")
    p.set_defaults(func=cmd_data)

    p = sub.add_parser("demo_kmeans", help="6 行手算表的一步 assign/update")
    p.set_defaults(func=cmd_demo_kmeans)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--k", type=int, required=True, help="簇数；先跑 elbow 再选")
    common.add_argument("--seed", type=int, default=2032)

    p = sub.add_parser("kmeans", parents=[common], help="拟合 KMeans")
    p.set_defaults(func=cmd_kmeans)

    p = sub.add_parser("raw_vs_scaled", parents=[common], help="不缩放 vs 缩放")
    p.set_defaults(func=cmd_raw_vs_scaled)

    p = sub.add_parser("elbow", help="k=2..8 的 inertia/轮廓系数")
    p.add_argument("--kmin", type=int, default=2)
    p.add_argument("--kmax", type=int, default=8)
    p.add_argument("--seed", type=int, default=2032)
    p.set_defaults(func=cmd_elbow)

    p = sub.add_parser("stability", parents=[common], help="seed/子样本 ARI")
    p.add_argument("--n-boot", dest="n_boot", type=int, default=10)
    p.set_defaults(func=cmd_stability)

    p = sub.add_parser("pca", help="z-score 后 SVD = PCA")
    p.add_argument("--components", type=int, default=2)
    p.set_defaults(func=cmd_pca)

    p = sub.add_parser("tsne", help="t-SNE 二维可视化")
    p.add_argument("--perplexity", type=float, default=30.0)
    p.add_argument("--seed", type=int, default=2032)
    p.add_argument("--variants", action="store_true")
    p.add_argument("--subset", type=int, default=None, help="随机抽样行数；只用于看图")
    p.add_argument("--k", type=int, default=None, help="可选：按该 k 的 KMeans 标签着色")
    p.add_argument("--plot", action="store_true", help="保存 exports/tsne_*.png")
    p.set_defaults(func=cmd_tsne)

    p = sub.add_parser("profile", parents=[common], help="簇画像")
    p.set_defaults(func=cmd_profile)

    p = sub.add_parser("anomaly", parents=[common], help="距离型异常 + 复核清单")
    p.add_argument("--share", type=float, default=0.02)
    p.add_argument("--top", type=int, default=20)
    p.set_defaults(func=cmd_anomaly)

    p = sub.add_parser("compare", parents=[common], help="对照汇总")
    p.set_defaults(func=cmd_compare)

    p = sub.add_parser("report", parents=[common], help="一页报告")
    p.add_argument("--share", type=float, default=0.02)
    p.add_argument("--write", action="store_true")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("kmeanspp", parents=[common], help="L3：k-means++ 对照")
    p.set_defaults(func=cmd_kmeanspp)

    p = sub.add_parser("recon_anomaly", parents=[common], help="L3：PCA 重构误差异常")
    p.add_argument("--components", type=int, default=2)
    p.add_argument("--share", type=float, default=0.02)
    p.set_defaults(func=cmd_recon_anomaly)

    p = sub.add_parser("isolation", parents=[common], help="L3：IsolationForest 对照")
    p.add_argument("--share", type=float, default=0.02)
    p.set_defaults(func=cmd_isolation)

    p = sub.add_parser("check", help="不变量检查")
    p.set_defaults(func=cmd_check)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
