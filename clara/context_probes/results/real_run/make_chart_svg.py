"""Dependency-free SVG render of the real-run curves.

make_chart.py (matplotlib) is the canonical renderer and matches the mock
run's PNG, but matplotlib isn't installed everywhere. This produces an
equivalent two-panel SVG using only the standard library, so the baseline
curve is viewable without adding a dependency.

Run from this directory:
    python make_chart_svg.py
"""
import json

results = json.load(open("context_probe_results.json"))

arms = [a for a in ["rag_live", "rag_session"] if a in results]
labels = {
    "rag_live": "Live RAG (production: query = last message)",
    "rag_session": "Live RAG (conversation-aware query)",
}
colors = {"rag_live": "#1f77b4", "rag_session": "#2ca02c"}

DDS = [0, 1, 3, 6]
CHANCE = 10 / 60

# panel geometry
PW, PH = 460, 340          # plot area
PADL, PADT = 70, 60
GAP = 90
W = PADL + PW * 2 + GAP + 40
H = PADT + PH + 90


def x_of(panel, dd):
    x0 = PADL + panel * (PW + GAP)
    return x0 + (DDS.index(dd) / (len(DDS) - 1)) * PW


def y_of(rate):
    return PADT + (1 - rate) * PH


def polyline(panel, ys, color, width, dash=None):
    pts = " ".join(f"{x_of(panel, dd):.1f},{y_of(y):.1f}" for dd, y in zip(DDS, ys))
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="{width}"{d}/>'


def dots(panel, ys, color):
    return "".join(
        f'<circle cx="{x_of(panel, dd):.1f}" cy="{y_of(y):.1f}" r="3.5" fill="{color}"/>'
        for dd, y in zip(DDS, ys)
    )


svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
       f'font-family="Helvetica,Arial,sans-serif" font-size="12">']
svg.append(f'<rect width="{W}" height="{H}" fill="white"/>')
svg.append(f'<text x="{W/2}" y="26" text-anchor="middle" font-size="15" '
           f'font-weight="bold">Context-dependent probes — real CLARA RAG path (baseline for NextLat)</text>')

panel_titles = ["Grounded (dashed) vs. attended (solid)", "Attended rate (doc actually used)"]
for panel in range(2):
    x0 = PADL + panel * (PW + GAP)
    # axes
    svg.append(f'<line x1="{x0}" y1="{PADT}" x2="{x0}" y2="{PADT+PH}" stroke="#333"/>')
    svg.append(f'<line x1="{x0}" y1="{PADT+PH}" x2="{x0+PW}" y2="{PADT+PH}" stroke="#333"/>')
    # y gridlines / labels
    for frac in [0, 0.25, 0.5, 0.75, 1.0]:
        yy = y_of(frac)
        svg.append(f'<line x1="{x0}" y1="{yy:.1f}" x2="{x0+PW}" y2="{yy:.1f}" stroke="#e5e5e5"/>')
        svg.append(f'<text x="{x0-8}" y="{yy+4:.1f}" text-anchor="end" fill="#555">{frac:.2f}</text>')
    # x labels
    for dd in DDS:
        xx = x_of(panel, dd)
        svg.append(f'<text x="{xx:.1f}" y="{PADT+PH+18}" text-anchor="middle" fill="#555">{dd}</text>')
    svg.append(f'<text x="{x0+PW/2}" y="{PADT+PH+40}" text-anchor="middle" fill="#333">'
               f'Drift distance (off-topic turns before probe)</text>')
    svg.append(f'<text x="{x0+PW/2}" y="{PADT-16}" text-anchor="middle" font-weight="bold">{panel_titles[panel]}</text>')
    # chance line on panel 0
    if panel == 0:
        yc = y_of(CHANCE)
        svg.append(f'<line x1="{x0}" y1="{yc:.1f}" x2="{x0+PW}" y2="{yc:.1f}" '
                   f'stroke="#999" stroke-dasharray="2,3"/>')
        svg.append(f'<text x="{x0+PW-4}" y="{yc-4:.1f}" text-anchor="end" fill="#999">chance (top-10 of 60)</text>')
    # curves
    for arm in arms:
        attended = [results[arm][str(d)]["attended_rate"] for d in DDS]
        svg.append(polyline(panel, attended, colors[arm], 2.4))
        svg.append(dots(panel, attended, colors[arm]))
        if panel == 0:
            grounding = [results[arm][str(d)]["grounding_rate"] for d in DDS]
            svg.append(polyline(panel, grounding, colors[arm], 1.4, dash="5,4"))
            svg.append(dots(panel, grounding, colors[arm]))

# legend
ly = PADT + PH + 62
lx = PADL
for arm in arms:
    svg.append(f'<line x1="{lx}" y1="{ly}" x2="{lx+26}" y2="{ly}" stroke="{colors[arm]}" stroke-width="2.4"/>')
    svg.append(f'<text x="{lx+32}" y="{ly+4}" fill="#333">{labels[arm]}</text>')
    lx += 32 + len(labels[arm]) * 6.6 + 24

svg.append('</svg>')
open("context_probe_curves.svg", "w").write("\n".join(svg))
print("Saved context_probe_curves.svg")
