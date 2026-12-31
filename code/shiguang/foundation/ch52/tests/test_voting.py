from __future__ import annotations

from types import SimpleNamespace

from tasks import make_tasks
from voting import maj_at_k, majority_vote, normalize_answer, pass_at_k, summarize


def chain(answer: int | str | None) -> SimpleNamespace:
    return SimpleNamespace(answer=answer)


def test_normalize_common_spellings() -> None:
    assert normalize_answer(260) == 260
    assert normalize_answer("260") == 260
    assert normalize_answer("260.0") == 260
    assert normalize_answer("约 260 元") == 260
    assert normalize_answer("¥260") == 260
    assert normalize_answer("没有答案") is None
    assert normalize_answer(None) is None
    assert normalize_answer(True) is None


def test_majority_and_tie() -> None:
    assert majority_vote([1, 2, 2]) == 2
    assert majority_vote([1, 2]) == 1
    assert majority_vote([1, 2, 2, 3, 3]) == 1
    assert majority_vote([None, None]) is None
    assert majority_vote([None, 2, 2]) == 2


def test_pass_and_maj_normalize() -> None:
    task = make_tasks()[0]
    correct = task.answer_yuan
    wrong = correct + 1
    assert pass_at_k([chain(str(wrong)), chain(f"约 {correct} 元")], task)
    assert not pass_at_k([chain(str(wrong)), chain(str(wrong + 1))], task)
    assert maj_at_k([chain(f"{correct}.0"), chain(f"¥{correct}"), chain(wrong)], task)
    assert not maj_at_k([chain(wrong), chain(wrong), chain(correct)], task)


def test_summarize() -> None:
    task = make_tasks()[0]
    result = summarize([chain(task.answer_yuan), chain(task.answer_yuan)], task)
    assert result["n"] == 2
    assert result["vote"] == task.answer_yuan
    assert result["pass"] == 1
    assert result["maj"] == 1
