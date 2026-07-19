"""
train_nextlat.py — distill the NextLat v1 transition net onto the rag_session teacher.

Loads train/teacher_cache.npz (student per-turn embeds + teacher accumulated-text
embeds), rolls the recurrent transition over each session, and trains f so the
post-turn state s_t matches the teacher target y_t.

Loss = mean over turns of (1 - cos(s_t, y_t))  +  lambda * MSE(s_t, y_t)
Cosine dominates (retrieval is cosine); a small MSE term keeps scale sane.

Held-out: teacher_cache is built ONLY from train_sessions.json, which is disjoint
from the 288 eval probe sessions (verified at generation time). This script never
sees the eval set.

Writes train/nextlat_v1.pt  (state_dict + config).
"""
from __future__ import annotations
import argparse, json, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from model import NextLatTransition, STATE_DIM


def load_cache(path):
    z = np.load(path)
    vecs = torch.from_numpy(z["vecs"])            # [U, 384] unit vectors
    lengths = z["lengths"]                          # [N]
    flat_turn = z["flat_turn"]; flat_acc = z["flat_acc"]
    # rebuild per-session index lists
    sessions=[]; off=0
    for L in lengths:
        sessions.append((flat_turn[off:off+L].copy(), flat_acc[off:off+L].copy()))
        off += L
    return vecs, sessions


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(HERE/"teacher_cache.npz"))
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=1e-3)
    ap.add_argument("--hidden", type=int, default=512)
    ap.add_argument("--mse-lambda", type=float, default=0.1)
    ap.add_argument("--val-frac", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=str(HERE/"nextlat_v1.pt"))
    args = ap.parse_args()

    torch.manual_seed(args.seed); np.random.seed(args.seed)
    vecs, sessions = load_cache(args.cache)
    N = len(sessions)
    print(f"loaded {N} sessions, {vecs.shape[0]} unique vecs", file=sys.stderr)

    idx = np.random.permutation(N)
    n_val = int(N*args.val_frac)
    val_idx, tr_idx = idx[:n_val], idx[n_val:]

    model = NextLatTransition(dim=STATE_DIM, hidden=args.hidden)
    opt = torch.optim.Adam(model.parameters(), lr=args.lr)

    def batch_loss(batch_ids, train=True):
        total=0.0; nturns=0
        # per-session roll (variable length); accumulate loss then step per batch
        losses=[]
        for si in batch_ids:
            tids, aids = sessions[si]
            x = vecs[tids]            # [T,384] student inputs
            y = vecs[aids]            # [T,384] teacher targets
            T = x.shape[0]
            s = torch.zeros(1, STATE_DIM)
            states=[]
            for t in range(T):
                s = model(s, x[t:t+1])
                states.append(s)
            S = torch.cat(states,0)   # [T,384]
            cos = 1 - (S*y).sum(-1)                 # [T]
            mse = ((S-y)**2).sum(-1)                # [T]
            losses.append(cos.mean() + args.mse_lambda*mse.mean())
        loss = torch.stack(losses).mean()
        return loss

    t0=time.time()
    for ep in range(args.epochs):
        model.train()
        perm = np.random.permutation(tr_idx)
        run=0.0; nb=0
        for b in range(0, len(perm), args.batch):
            bids = perm[b:b+args.batch]
            opt.zero_grad()
            loss = batch_loss(bids, train=True)
            loss.backward(); opt.step()
            run += loss.item(); nb+=1
        # val
        model.eval()
        with torch.no_grad():
            vloss = batch_loss(val_idx[:512]).item()
        print(f"epoch {ep+1}/{args.epochs}  train_loss {run/nb:.4f}  val_loss {vloss:.4f}  "
              f"({time.time()-t0:.0f}s)", file=sys.stderr)

    torch.save({"state_dict": model.state_dict(),
                "config": {"dim": STATE_DIM, "hidden": args.hidden}}, args.out)
    print(f"saved {args.out}", file=sys.stderr)

if __name__ == "__main__":
    main()
