"""C7《分布式训练基础》：模型配置与显存账的数据结构。

只做纸面显存算账；不训练模型、不调用 GPU、不导入深度学习框架。
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

GB = 1_000_000_000  # 十进制 GB
GIB = 1 << 30  # GiB，仅作换算提示

PRECISION_BYTES = {"bf16": 2, "fp16": 2, "fp32": 4}
OPTIMIZERS = ("adam", "sgd_momentum", "sgd")
TRAINABLE_MODES = ("full", "lora")

REQUIRED_FIELDS = (
    "name",
    "total_params",
    "layers",
    "hidden",
    "intermediate",
    "heads",
    "precision",
    "optimizer",
    "micro_batch",
    "seq_len",
    "activation_factor",
    "headroom_ratio",
    "trainable",
    "trainable_ratio",
)


class ConfigError(ValueError):
    """配置缺字段或取值非法。"""


@dataclass(frozen=True)
class ModelConfig:
    name: str
    total_params: float
    layers: int
    hidden: int
    intermediate: int
    heads: int
    precision: str
    optimizer: str
    micro_batch: int
    seq_len: int
    activation_factor: float
    headroom_ratio: float
    trainable: str
    trainable_ratio: float

    @property
    def param_bytes(self) -> int:
        return PRECISION_BYTES[self.precision]


def validate_config(cfg: ModelConfig) -> None:
    if cfg.precision not in PRECISION_BYTES:
        raise ConfigError(f"unknown precision: {cfg.precision}")
    if cfg.optimizer not in OPTIMIZERS:
        raise ConfigError(f"unknown optimizer: {cfg.optimizer}")
    if cfg.trainable not in TRAINABLE_MODES:
        raise ConfigError(f"unknown trainable mode: {cfg.trainable}")
    if cfg.total_params <= 0:
        raise ConfigError("total_params must be > 0")
    if cfg.layers <= 0 or cfg.hidden <= 0 or cfg.intermediate <= 0 or cfg.heads <= 0:
        raise ConfigError("layers/hidden/intermediate/heads must be > 0")
    if cfg.micro_batch <= 0 or cfg.seq_len <= 0:
        raise ConfigError("micro_batch/seq_len must be > 0")
    if cfg.trainable == "lora" and not (0.0 < cfg.trainable_ratio < 1.0):
        raise ConfigError("lora trainable_ratio must be in (0, 1)")
    if cfg.trainable == "full" and cfg.trainable_ratio != 1.0:
        raise ConfigError("full trainable_ratio must be 1.0")
    if cfg.headroom_ratio < 0 or cfg.activation_factor <= 0:
        raise ConfigError("headroom_ratio must be >= 0 and activation_factor > 0")


def config_from_dict(data: dict) -> ModelConfig:
    missing = [k for k in REQUIRED_FIELDS if k not in data]
    if missing:
        raise ConfigError(f"missing fields: {', '.join(missing)}")
    cfg = ModelConfig(
        name=str(data["name"]),
        total_params=float(data["total_params"]),
        layers=int(data["layers"]),
        hidden=int(data["hidden"]),
        intermediate=int(data["intermediate"]),
        heads=int(data["heads"]),
        precision=str(data["precision"]),
        optimizer=str(data["optimizer"]),
        micro_batch=int(data["micro_batch"]),
        seq_len=int(data["seq_len"]),
        activation_factor=float(data["activation_factor"]),
        headroom_ratio=float(data["headroom_ratio"]),
        trainable=str(data["trainable"]),
        trainable_ratio=float(data["trainable_ratio"]),
    )
    validate_config(cfg)
    return cfg


def load_config(path: str | Path) -> ModelConfig:
    raw = Path(path).read_text(encoding="utf-8")
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ConfigError(f"invalid json: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("config must be a json object")
    return config_from_dict(data)
