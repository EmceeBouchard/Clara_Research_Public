import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

results = json.load(open("context_probe_results.json"))

arms = ["kv_only", "rag_query_grounded", "nextlat_linear"]
labels = {"kv_only": "KV-only (no retrieval)",
          "rag_query_grounded": "RAG (unweighted query-grounded)",
          "nextlat_linear": "NextLat (linear EMA)"}
colors = {"kv_only": "#999999", "rag_query_grounded": "#1f77b4", "nextlat_linear": "#d62728"}

fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))

for arm in arms:
    dds = sorted(int(k) for k in results[arm].keys())
    grounding = [results[arm][str(d)]["grounding_rate"] for d in dds]
    attended = [results[arm][str(d)]["attended_rate"] for d in dds]
    axes[0].plot(dds, grounding, marker="o", linestyle="--", alpha=0.55,
                 color=colors[arm], linewidth=1.5)
    axes[0].plot(dds, attended, marker="o", label=labels[arm], color=colors[arm], linewidth=2.2)
    axes[1].plot(dds, attended, marker="o", label=labels[arm], color=colors[arm], linewidth=2)

axes[0].set_title("Grounded (dashed, faint) vs. actually attended (solid)\nthe gap = 'right doc was there, wrong doc got used'")
axes[0].set_xlabel("Drift distance (off-topic turns before probe)")
axes[0].set_ylabel("Rate")
axes[0].set_ylim(-0.05, 1.05)

axes[1].set_title("Attended rate\n(target doc actually used for the answer)")
axes[1].set_xlabel("Drift distance (off-topic turns before probe)")
axes[1].set_ylabel("Attended rate")
axes[1].set_ylim(-0.05, 1.05)

for ax in axes:
    ax.grid(alpha=0.25)
    ax.set_xticks([0, 1, 3, 6])

axes[1].legend(loc="lower left", fontsize=8, framealpha=0.9)
fig.suptitle("Context-dependent probes: the metric the old benchmark couldn't take",
             fontsize=11, fontweight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig("context_probe_curves.png", dpi=160)
print("Saved context_probe_curves.png")
