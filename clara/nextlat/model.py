"""
model.py — NextLat v1 fixed-size recurrent retrieval-state predictor.

A single fixed-width state vector s in R^D (D = 384, matching all-MiniLM-L6-v2)
is maintained across a session and updated once per user turn by a small
learned transition network:

    s_t = f(s_{t-1}, embed(turn_t))

f is a GRU-style gated cell (update/reset gates) mapping (state, turn_embed)
to a new state, followed by L2 normalization so the state lives on the same
unit sphere as the sentence embeddings it is distilled toward.

Training target (distillation): s_t should approximate
    embed(accumulated session text through turn t)   [the rag_session teacher]
so that retrieving on s_t reproduces the conversation-aware retrieval that
rag_session gets by re-embedding the whole growing session every turn — but at
O(1) per-turn cost (one turn embedding + one transition step) instead of the
teacher's O(session length) re-embedding.

Nothing in this module imports or touches backend/ production code.
"""
from __future__ import annotations
import torch
import torch.nn as nn
import torch.nn.functional as F

STATE_DIM = 384  # all-MiniLM-L6-v2 output dim


class NextLatTransition(nn.Module):
    """GRU-style gated transition f(state, turn_embed) -> new_state (L2-normed)."""

    def __init__(self, dim: int = STATE_DIM, hidden: int = 512):
        super().__init__()
        self.dim = dim
        # gates take [state ; turn_embed] -> dim
        self.w_z = nn.Linear(2 * dim, dim)   # update gate
        self.w_r = nn.Linear(2 * dim, dim)   # reset gate
        # candidate takes [r*state ; turn_embed] through a hidden bottleneck
        self.w_h1 = nn.Linear(2 * dim, hidden)
        self.w_h2 = nn.Linear(hidden, dim)

    def forward(self, state: torch.Tensor, turn_embed: torch.Tensor) -> torch.Tensor:
        xz = torch.cat([state, turn_embed], dim=-1)
        z = torch.sigmoid(self.w_z(xz))
        r = torch.sigmoid(self.w_r(xz))
        xh = torch.cat([r * state, turn_embed], dim=-1)
        cand = self.w_h2(F.gelu(self.w_h1(xh)))
        new_state = (1 - z) * state + z * cand
        return F.normalize(new_state, dim=-1)

    def init_state(self, batch: int, device=None) -> torch.Tensor:
        # start from the zero vector; first turn's candidate seeds the state
        return torch.zeros(batch, self.dim, device=device)


def roll_session(model: NextLatTransition, turn_embeds: torch.Tensor) -> torch.Tensor:
    """Run the transition over a [T, D] stack of per-turn embeddings for ONE
    session; return the [T, D] stack of post-turn states."""
    T = turn_embeds.shape[0]
    s = model.init_state(1, device=turn_embeds.device)  # [1, D]
    states = []
    for t in range(T):
        s = model(s, turn_embeds[t:t+1])
        states.append(s)
    return torch.cat(states, dim=0)  # [T, D]
