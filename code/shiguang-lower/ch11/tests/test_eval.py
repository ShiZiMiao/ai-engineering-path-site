import math

from baseline import ngram_ppl
from evaluate import overfit_gap, ppl_from_loss


def test_ppl_and_gap():
    assert ppl_from_loss(0.0) == 1.0
    assert math.isclose(ppl_from_loss(math.log(4.0)), 4.0, rel_tol=1e-9)
    assert overfit_gap(1.0, 2.0) == 1.0


def test_ngram_ppl_is_finite():
    train = [[1, 2, 3, 4], [1, 2, 3, 5], [1, 2, 4, 5]]
    val = [[1, 2, 3, 4]]
    ppl = ngram_ppl(train, val, vocab_size=8, n=2)
    assert ppl > 0 and math.isfinite(ppl)
