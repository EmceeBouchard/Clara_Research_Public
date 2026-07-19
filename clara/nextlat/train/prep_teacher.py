"""
prep_teacher.py — precompute student inputs + teacher targets for NextLat v1.

For each training session and each turn t:
  student input  x_t = embed(turn_t text)
  teacher target y_t = embed(concatenation of all user turn texts through t)
                       == the rag_session query embedding at turn t

Embeddings come from the SAME ONNX all-MiniLM-L6-v2 the live adapter uses.
Turn texts and accumulated prefixes are heavily repeated across sessions, so
we embed only the UNIQUE strings once and assemble per-session tensors from a
lookup — this turns ~120k embed calls into a few thousand.

Writes train/teacher_cache.npz:  (packed ragged arrays + offsets)
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef

HERE = Path(__file__).resolve().parent
SESS_PATH = HERE / "train_sessions.json"
OUT = HERE / "teacher_cache.npz"

def main():
    sessions = json.loads(SESS_PATH.read_text())
    # collect unique per-turn texts and unique accumulated prefixes
    uniq = {}   # string -> index
    def uid(s):
        if s not in uniq: uniq[s] = len(uniq)
        return uniq[s]

    per_session = []  # list of (turn_ids[list], acc_ids[list], is_probe[list])
    for sess in sessions:
        turn_ids, acc_ids, probe = [], [], []
        acc_parts = []
        for turn in sess["turns"]:
            txt = turn.get("text","") or ""
            turn_ids.append(uid(txt))
            acc_parts.append(txt)
            acc = " ".join(acc_parts).strip()
            acc_ids.append(uid(acc))
            probe.append(bool(turn.get("is_probe", False)))
        per_session.append((turn_ids, acc_ids, probe))

    strings = [None]*len(uniq)
    for s,i in uniq.items(): strings[i]=s
    print(f"{len(sessions)} sessions | {len(strings)} unique strings to embed", file=sys.stderr)

    embed = ef.ONNXMiniLM_L6_V2()
    # batch embed
    B=256; vecs=np.zeros((len(strings),384),dtype=np.float32)
    for i in range(0,len(strings),B):
        chunk = strings[i:i+B]
        vecs[i:i+len(chunk)] = np.asarray(embed(chunk),dtype=np.float32)
        if i % (B*20)==0: print(f"  embedded {i}/{len(strings)}", file=sys.stderr)
    # L2 normalize (cosine space)
    vecs /= (np.linalg.norm(vecs,axis=1,keepdims=True)+1e-9)

    # pack ragged per-session sequences
    lengths = np.array([len(t[0]) for t in per_session], dtype=np.int32)
    flat_turn = np.concatenate([np.array(t[0],dtype=np.int32) for t in per_session])
    flat_acc  = np.concatenate([np.array(t[1],dtype=np.int32) for t in per_session])
    flat_probe= np.concatenate([np.array(t[2],dtype=np.bool_) for t in per_session])

    np.savez_compressed(OUT,
        vecs=vecs, lengths=lengths,
        flat_turn=flat_turn, flat_acc=flat_acc, flat_probe=flat_probe)
    print(f"wrote {OUT.name}: vecs {vecs.shape}, {len(sessions)} sessions, "
          f"{lengths.sum()} total turns", file=sys.stderr)

if __name__ == "__main__":
    main()
