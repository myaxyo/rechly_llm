"""The chunked gated delta rule used for training must match mlx_lm's reference loop."""
import sys
from pathlib import Path

import pytest

mx = pytest.importorskip("mlx.core")
pytest.importorskip("mlx_lm.models.gated_delta")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from mlx_lm.models import gated_delta  # noqa: E402
import train_rechly  # noqa: E402


def _inputs(B, T, Hk, Hv, Dk, Dv, seed=0):
    mx.random.seed(seed)
    q = mx.random.normal((B, T, Hk, Dk))
    k = mx.random.normal((B, T, Hk, Dk))
    q, k = gated_delta.normalize_qk(q, k, inv_scale=Dk ** -0.5, eps=1e-6)
    v = mx.random.normal((B, T, Hv, Dv))
    g = mx.exp(-mx.random.uniform(0.0, 0.5, (B, T, Hv)))
    beta = mx.sigmoid(mx.random.normal((B, T, Hv)))
    state = mx.random.normal((B, Hv, Dv, Dk)) * 0.1
    return q, k, v, g, beta, state


@pytest.mark.parametrize("T", [1, 37, 64, 150])
def test_matches_reference(T):
    q, k, v, g, beta, state = _inputs(2, T, 2, 4, 32, 16)
    y_ref, s_ref = train_rechly._reference_ops(q, k, v, g, beta, state)
    y, s = train_rechly.gated_delta_chunked(q, k, v, g, beta, state)
    assert mx.allclose(y, y_ref, atol=2e-4, rtol=1e-3).item()
    assert mx.allclose(s, s_ref, atol=2e-4, rtol=1e-3).item()


def test_gradients_match_reference():
    q, k, v, g, beta, state = _inputs(1, 90, 2, 2, 32, 16, seed=1)

    def loss(fn, q, v):
        y, s = fn(q, k, v, g, beta, state)
        return (y ** 2).sum() + s.sum()

    g_ref = mx.grad(lambda q, v: loss(train_rechly._reference_ops, q, v), argnums=(0, 1))(q, v)
    g_new = mx.grad(lambda q, v: loss(train_rechly.gated_delta_chunked, q, v), argnums=(0, 1))(q, v)
    for a, b in zip(g_ref, g_new):
        assert mx.allclose(a, b, atol=1e-3, rtol=1e-3).item()
