"""Chart the real-run results (live CLARA RAG path) in the same visual
language as results/make_chart.py, so the baseline curve reads at a glance
next to the mock reference run.

Run from this directory:
    python make_chart.py
"""
import json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

results = json.load(open("context_probe_results.json"))

# Only chart arms that are actually present in the results file.
arms = [a for a in ["rag_live", "rag_session"] if a in results]
labels = {
    "rag_live": "Live RAG (production: query = last message)",
    "rag_session": "Live RAG (conversation-aware query)",
}
colors = {"rag_live": "#1f77b4", "rag_session": "#2ca02c"}

fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))

for arm in arms:
    dds = sorted(int(k) for k in results[arm].keys())
    grounding = [results[arm][str(d)]["grounding_rate"] for d in dds]
    attended = [results[arm][str(d)]["attended_rate"] for d in dds]
    axes[0].plot(dds, grounding, marker="o", linestyle="--", alpha=0.55,
                 color=colors[arm], linewidth=1.5)
    axes[0].plot(dds, attended, marker="o", label=labels[arm], color=colors[arm], linewidth=2.2)
    axes[1].plot(dds, attended, marker="o", label=labels[arm], color=colors[arm], linewidth=2)

# chance reference: target in a top-10 surfaced set drawn from 60 docs
axes[0].axhline(10 / 60, color="#999999", linestyle=":", linewidth=1,
                label="chance grounding (top-10 of 60)")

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

axes[0].legend(loc="upper right", fontsize=7.5, framealpha=0.9)
axes[1].legend(loc="lower left", fontsize=8, framealpha=0.9)
fig.suptitle("Context-dependent probes — real CLARA RAG path (baseline for NextLat)",
             fontsize=11, fontweight="bold")
fig.tight_layout(rect=[0, 0, 1, 0.94])
fig.savefig("context_probe_curves.png", dpi=160)
print("Saved context_probe_curves.png")
