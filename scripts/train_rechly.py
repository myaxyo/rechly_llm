#!/usr/bin/env python3
"""LoRA fine-tuning of Rechly models with mlx_lm, with a fast training path for Qwen3.5.

Qwen3.5 mixes normal attention with gated-delta-net linear attention. Its Metal kernel has
no backward pass, so for training mlx_lm falls back to a per-token Python loop that keeps
every step's state: ~14 GB per 1,000 tokens on the 0.8B model and ~70 tokens/s.

This wrapper swaps in the chunkwise-parallel form of the gated delta rule (Yang et al.,
"Gated Delta Networks", 2024; same algorithm as flash-linear-attention's
chunk_gated_delta_rule): inside a chunk of 64 tokens everything is matrix products, and
only one state per chunk is carried. The maths is the same recurrence
    S_t = g_t S_{t-1} (I - b_t k_t k_t^T) + b_t v_t k_t^T,   y_t = S_t q_t
and tests/test_gated_delta_chunked.py checks it against mlx_lm's reference loop.

Usage (all mlx_lm lora flags pass through):
    python scripts/train_rechly.py -c configs/lora_qwen35.yaml --model Qwen/Qwen3.5-0.8B \
        --train --data data/generated/rechly_v2 --iters 4000 --adapter-path adapters/rechly-v2-0.8b
"""
import os
import sys

import mlx.core as mx

from mlx_lm.models import gated_delta

CHUNK = 64
_reference_ops = gated_delta.gated_delta_ops


_LEVEL_MASKS = {}


def _level_masks(c):
    """For block sizes 1, 2, 4, ...: masks of the lower-left sub-block inside each 2b-block."""
    if c not in _LEVEL_MASKS:
        idx = mx.arange(c)
        masks, b = [], 1
        while b < c:
            same_pair = (idx[:, None] // (2 * b)) == (idx[None, :] // (2 * b))
            lower_left = ((idx[:, None] // b) % 2 == 1) & ((idx[None, :] // b) % 2 == 0)
            masks.append(same_pair & lower_left)
            b *= 2
        _LEVEL_MASKS[c] = masks
    return _LEVEL_MASKS[c]


def _strict_lower_inverse(m):
    """(I + M)^-1 for strictly lower-triangular M (chunk size a power of two).

    Recursive block inversion done level by level: with X the inverse of the block diagonal
    at block size b, the inverse at size 2b is X - X @ M_ll @ X, where M_ll holds only the
    lower-left sub-blocks. log2(C) levels of matmuls, numerically the standard triangular
    inverse (a plain power series loses precision when keys are correlated)."""
    c = m.shape[-1]
    x = mx.broadcast_to(mx.eye(c, dtype=m.dtype), m.shape)
    for mask in _level_masks(c):
        x = x - x @ mx.where(mask, m, 0.0) @ x
    return x


def gated_delta_chunked(q, k, v, g, beta, state=None, mask=None):
    """Drop-in for mlx_lm gated_delta_ops with scalar (per-head) gates.

    q, k: [B, T, Hk, Dk]; v: [B, T, Hv, Dv]; g, beta: [B, T, Hv]; state: [B, Hv, Dv, Dk]
    Returns y: [B, T, Hv, Dv] (q.dtype) and the final state [B, Hv, Dv, Dk] (float32).
    """
    if g.ndim != 3:
        return _reference_ops(q, k, v, g, beta, state, mask)
    B, T, Hk, Dk = q.shape
    Hv, Dv = v.shape[-2:]
    out_dtype = q.dtype
    if (repeat_factor := Hv // Hk) > 1:
        q = mx.repeat(q, repeat_factor, -2)
        k = mx.repeat(k, repeat_factor, -2)
    if state is None:
        state = mx.zeros((B, Hv, Dv, Dk), dtype=mx.float32)

    f32 = mx.float32
    # [B, H, T, D] layout, float32 for the recurrence
    q = q.astype(f32).transpose(0, 2, 1, 3)
    k = k.astype(f32).transpose(0, 2, 1, 3)
    v = v.astype(f32).transpose(0, 2, 1, 3)
    beta = beta.astype(f32).transpose(0, 2, 1)
    logg = mx.log(mx.maximum(g.astype(f32), 1e-30)).transpose(0, 2, 1)
    if mask is not None:
        keep = mask.astype(f32).reshape(B, 1, T)
        beta = beta * keep
        logg = logg * keep  # g = 1 where masked: state passes through unchanged

    pad = (-T) % CHUNK
    if pad:
        q = mx.pad(q, [(0, 0), (0, 0), (0, pad), (0, 0)])
        k = mx.pad(k, [(0, 0), (0, 0), (0, pad), (0, 0)])
        v = mx.pad(v, [(0, 0), (0, 0), (0, pad), (0, 0)])
        beta = mx.pad(beta, [(0, 0), (0, 0), (0, pad)])
        logg = mx.pad(logg, [(0, 0), (0, 0), (0, pad)])
    N = (T + pad) // CHUNK
    C = CHUNK

    q = q.reshape(B, Hv, N, C, Dk)
    k = k.reshape(B, Hv, N, C, Dk)
    v = v.reshape(B, Hv, N, C, Dv)
    beta = beta.reshape(B, Hv, N, C)
    gcum = mx.cumsum(logg.reshape(B, Hv, N, C), axis=-1)  # log decay from chunk start, inclusive

    idx = mx.arange(C)
    lower_incl = idx[:, None] >= idx[None, :]
    lower_strict = idx[:, None] > idx[None, :]
    diff = gcum[..., :, None] - gcum[..., None, :]
    decay = mx.where(lower_incl, mx.exp(mx.where(lower_incl, diff, 0.0)), 0.0)  # [B,H,N,C,C]

    k_beta = k * beta[..., None]
    m = mx.where(lower_strict, (k_beta @ k.swapaxes(-1, -2)) * decay, 0.0)
    t_inv = _strict_lower_inverse(m)
    u = t_inv @ (v * beta[..., None])                       # [B,H,N,C,Dv]
    w = t_inv @ (k_beta * mx.exp(gcum)[..., None])          # [B,H,N,C,Dk]
    attn = mx.where(lower_incl, (q @ k.swapaxes(-1, -2)) * decay, 0.0)
    q_decayed = q * mx.exp(gcum)[..., None]
    g_last = gcum[..., -1]                                  # [B,H,N]
    k_tail = k * mx.exp(g_last[..., None] - gcum)[..., None]

    s = state.astype(f32).swapaxes(-1, -2)                  # [B,H,Dk,Dv]
    outs = []
    for i in range(N):
        v_new = u[:, :, i] - w[:, :, i] @ s
        outs.append(q_decayed[:, :, i] @ s + attn[:, :, i] @ v_new)
        s = s * mx.exp(g_last[:, :, i])[..., None, None] + k_tail[:, :, i].swapaxes(-1, -2) @ v_new
    y = mx.stack(outs, axis=2).reshape(B, Hv, N * C, Dv)[:, :, :T]
    return y.transpose(0, 2, 1, 3).astype(out_dtype), s.swapaxes(-1, -2)


def install():
    gated_delta.gated_delta_ops = gated_delta_chunked


def _closes_empty_think(tokenizer, messages, tools):
    """Tokens and loss offset for a record whose prompt ends in an open "<think>\n".

    Ollama renders Qwen3.5 prompts with thinking on unless the caller sends think=false,
    which the Rechly apps do not. Training half the records this way teaches the model to
    close the empty think block itself and answer directly, so either prompt form works."""
    full = tokenizer.apply_chat_template(messages, tools=tools, return_dict=False)
    # mlx_lm's tokenizer wrapper turns thinking on by default, so ask for both forms explicitly.
    plain = tokenizer.apply_chat_template(messages[:-1], tools=tools, add_generation_prompt=True,
                                          enable_thinking=False, return_dict=False)
    think = tokenizer.apply_chat_template(messages[:-1], tools=tools, add_generation_prompt=True,
                                          enable_thinking=True, return_dict=False)
    if full[:len(plain)] != plain or len(think) >= len(plain):
        return None
    closing = tokenizer.encode("\n</think>\n\n", add_special_tokens=False)
    return think + closing + full[len(plain):], len(think)


def install_think_mix(share=0.5):
    """Make ChatDataset render `share` of the records with an open think tag (Qwen3.5 only)."""
    import zlib

    from mlx_lm.tuner import datasets

    original = datasets.ChatDataset.process

    def process(self, d):
        messages = d[self.chat_key]
        if (self.mask_prompt and messages[-1].get("role") == "assistant"
                and "<think>" in (getattr(self.tokenizer, "chat_template", "") or "")
                and zlib.crc32(repr(messages).encode()) % 1000 < share * 1000):
            res = _closes_empty_think(self.tokenizer, messages, d.get("tools"))
            if res is None:
                raise ValueError("think mix could not be applied; the chat template changed")
            return res
        return original(self, d)

    datasets.ChatDataset.process = process


if __name__ == "__main__":
    install()
    install_think_mix(float(os.environ.get("RECHLY_THINK_SHARE", "0.6")))
    from mlx_lm import lora

    sys.argv[0] = "mlx_lm.lora"
    lora.main()
