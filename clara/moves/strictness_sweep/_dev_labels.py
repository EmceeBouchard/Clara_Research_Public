import json, sys
from pathlib import Path
import numpy as np
from chromadb.utils import embedding_functions as ef
IN = Path(sys.argv[1]); OUT = Path(sys.argv[2])
d = json.loads(IN.read_text())
model = ef.ONNXMiniLM_L6_V2()
def emb(texts):
    B = 512; out = np.zeros((len(texts), 384), dtype=np.float32)
    for i in range(0, len(texts), B): out[i:i+B] = np.asarray(model(texts[i:i+B]), dtype=np.float32)
    out /= (np.linalg.norm(out, axis=1, keepdims=True) + 1e-9); return out
WF = d["wf_moves"]; RZ = d["rz_moves"]
Pw = emb([d["wf_prototypes"][m] for m in WF]); Pr = emb([d["rz_prototypes"][m] for m in RZ])
u = d["units"]; X = emb([t["text"][:800] for t in u])
Sw = X @ Pw.T; Sr = X @ Pr.T
wf_idx = Sw.argmax(1).tolist()
rz_idx = Sr.argmax(1).tolist()
rz_amax = Sr.max(1).tolist()
json.dump({"wf_moves": WF, "rz_moves": RZ, "wf_idx": wf_idx, "rz_idx": rz_idx,
           "rz_amax": [float(x) for x in rz_amax]}, open(OUT, "w"))
print("labeled", len(u), "dev turns (wf argmax + rz argmax + rz amax)")
