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
RZ = d["rz_moves"]; Pr = emb([d["rz_prototypes"][m] for m in RZ])
u = d["units"]; X = emb([t["text"][:800] for t in u])
amax = (X @ Pr.T).max(1)
json.dump({"amax": [float(x) for x in amax]}, open(OUT, "w"))
print("embedded", len(u), "amax range", round(float(amax.min()), 3), round(float(amax.max()), 3))
