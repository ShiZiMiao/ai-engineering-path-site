"""C1 只读读取基础册第 47 章《P2 小 GPT》的 P2 教学语料（不修改源文件、不提交生成的语料）。

主路径（A）：公共包 `code/shiguang/common/data-pipeline/` 提供 `--corpus p2` 只读适配时，
由 `slice_manifest.py` 改为调用该适配。当前公共包尚未提供该开关，本模块默认走降级路径（B）：
只读导入基础册第 47 章 `code/shiguang/foundation/ch47/corpus.py`，在内存中生成 P2 语料；
`slice_manifest.py` 把快照写入临时目录做哈希与检查，退出时清理，不写入仓库。
直接运行 `python p2_readonly.py` 遇到输入或环境错误时打印 `input_error:` 并以退出码 2 结束。
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

SEED = 2041
RAW_DOCS = 12000
NEAR_DUP_THRESHOLD = 0.9
SPLIT_RATIOS = (0.8, 0.1, 0.1)


def ch47_dir() -> Path:
    """基础册第 47 章代码目录；可用环境变量 SHIGUANG_CH47_DIR 覆盖。"""
    override = os.environ.get("SHIGUANG_CH47_DIR")
    if override:
        return Path(override).expanduser().resolve()
    # code/shiguang/track-c/c01/p2_readonly.py -> code/shiguang
    shiguang = Path(__file__).resolve().parents[2]
    return shiguang / "foundation" / "ch47"


def load_ch47_corpus() -> ModuleType:
    """按文件路径只读导入 ch47/corpus.py，不复制生成器、不改源文件。"""
    path = ch47_dir() / "corpus.py"
    if not path.exists():
        raise FileNotFoundError(
            f"未找到基础册 ch47/corpus.py：{path}；请确认在仓库内运行，或设置 SHIGUANG_CH47_DIR"
        )
    spec = importlib.util.spec_from_file_location("c01_ch47_corpus", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法导入 {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["c01_ch47_corpus"] = module
    spec.loader.exec_module(module)
    return module


def load_p2(
    raw_docs: int = RAW_DOCS,
    seed: int = SEED,
    near_dup_threshold: float = NEAR_DUP_THRESHOLD,
    leaky: bool = False,
) -> dict[str, Any]:
    """返回 P2 语料 bundle：raw/clean/train/val/test（Record 列表）与 stats。"""
    corpus = load_ch47_corpus()
    first = Path(corpus.__file__).resolve().parents[1]
    second = Path(corpus.__file__).resolve().parents[2]
    in_repo = "foundation" in first.parts and "shiguang" in second.parts
    if not in_repo:
        raise RuntimeError(f"{corpus.__file__} 不像基础册 ch47 代码，拒绝使用")
    return corpus.build_corpus(
        raw_docs=raw_docs,
        seed=seed,
        near_dup_threshold=near_dup_threshold,
        split=SPLIT_RATIOS,
        leaky=leaky,
    )


def main() -> int:
    try:
        bundle = load_p2()
    except (FileNotFoundError, ImportError, RuntimeError, ValueError) as exc:
        print(f"input_error: {exc}", file=sys.stderr)
        return 2
    stats = bundle["stats"]
    print(
        "raw={raw} license_dropped={license_dropped} clean_dropped={clean_dropped} "
        "exact_dropped={exact_dropped} near_dropped={near_dropped} final={final} "
        "train/val/test={train}/{val}/{test} seed={seed}".format(**stats)
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
