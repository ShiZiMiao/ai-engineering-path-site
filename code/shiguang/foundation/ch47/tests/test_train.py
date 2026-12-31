from pathlib import Path

import torch

from model import GPTConfig
from train import TrainConfig, load_checkpoint, train_model


def test_two_step_train_and_checkpoint(tmp_path):
    torch.manual_seed(7)
    inputs = torch.randint(1, 64, (8, 15))
    targets = torch.randint(1, 64, (8, 15))
    data = {
        "train_inputs": inputs,
        "train_targets": targets,
        "val_inputs": inputs[:4],
        "val_targets": targets[:4],
        "pad_id": 0,
    }
    model_config = GPTConfig(
        vocab_size=64, d_model=32, n_heads=4, n_layers=1, d_ff=64, max_len=16, dropout=0.0
    )
    train_config = TrainConfig(
        batch_size=4,
        steps=2,
        lr=1e-3,
        weight_decay=0.0,
        warmup_steps=1,
        eval_every=1,
        log_every=1,
        seed=7,
    )
    run = train_model(
        model_config,
        train_config,
        data,
        "tokenizer.json",
        tmp_path,
        device="cpu",
        data_seed=2041,
        run_id="t",
    )
    assert run["run_id"] == "t"
    assert run["command"] == "python main.py train"
    assert "train_sequences" in run and "train_non_pad_tokens" in run
    assert Path(run["checkpoint"]).exists()
    metrics = (tmp_path / "t" / "metrics.csv").read_text(encoding="utf-8")
    assert "grad_norm" in metrics
    model, payload = load_checkpoint(run["checkpoint"], torch.device("cpu"))
    assert payload["model_config"]["d_model"] == 32
    assert model.config.vocab_size == 64
