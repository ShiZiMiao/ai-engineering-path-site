import pytest
import torch

from train_sft import build_labels, choose_adapter, collate_batch


def test_labels_mask_prompt_and_keep_response_and_eos():
    input_ids, labels, attention = build_labels([1, 2, 3], [4, 5], max_len=10, eos_id=9)
    assert input_ids == [1, 2, 3, 4, 5, 9]
    assert labels == [-100, -100, -100, 4, 5, 9]
    assert attention == [1, 1, 1, 1, 1, 1]


def test_response_truncated_with_eos_kept():
    input_ids, labels, _ = build_labels([1, 2, 3], [4, 5, 6, 7], max_len=6, eos_id=9)
    assert input_ids == [1, 2, 3, 4, 5, 9]
    assert labels == [-100, -100, -100, 4, 5, 9]


def test_prompt_too_long_raises():
    with pytest.raises(ValueError):
        build_labels([1, 2, 3], [4], max_len=3, eos_id=9)


def test_choose_adapter_empty_val_uses_last(tmp_path):
    assert choose_adapter(tmp_path, False) == "last"
    (tmp_path / "best").mkdir()
    assert choose_adapter(tmp_path, True) == "best"
    assert choose_adapter(tmp_path, False) == "last"


def test_collate_pads_labels_and_attention():
    batch = [
        {
            "input_ids": torch.tensor([1, 2, 9]),
            "labels": torch.tensor([-100, 2, 9]),
            "attention_mask": torch.tensor([1, 1, 1]),
        },
        {
            "input_ids": torch.tensor([3, 9]),
            "labels": torch.tensor([-100, 9]),
            "attention_mask": torch.tensor([1, 1]),
        },
    ]
    padded = collate_batch(batch, pad_id=0)
    assert padded["input_ids"].shape == (2, 3)
    assert padded["input_ids"][1].tolist() == [3, 9, 0]
    assert padded["labels"][1].tolist() == [-100, 9, -100]
    assert padded["attention_mask"][1].tolist() == [1, 1, 0]
