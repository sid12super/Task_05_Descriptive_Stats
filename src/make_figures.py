#!/usr/bin/env python3
"""
make_figures.py
===============
Generates the four figures referenced in README.md.

Every numeric series is read from the JSON emitted by lacrosse_ground_truth.py,
so the charts cannot drift from the answer key. The only hardcoded content is
the verdict matrix, which is a human judgement recorded in PROMPT_LOG.md.

Usage
-----
    python src/lacrosse_ground_truth.py cume.pdf --json ground_truth.json
    python src/make_figures.py ground_truth.json figures/
"""

from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

INK = "#1f1f1c"
MUTED = "#8a877f"
GRID = "#e2e1d9"
BLUE = "#2a78d6"
CORAL = "#eb6834"
GREEN = "#3f8f5f"
AMBER = "#d9a441"
GREY = "#b8b6ac"

plt.rcParams.update({
    "figure.dpi": 160,
    "savefig.dpi": 160,
    "font.size": 9,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": INK,
    "text.color": INK,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
})


def save(fig, out_dir: str, name: str) -> None:
    path = os.path.join(out_dir, name)
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  wrote {path}")


# ---------------------------------------------------------------------------
# Figure 1: verdict matrix
# ---------------------------------------------------------------------------
# Recorded verdicts from PROMPT_LOG.md. Checkable-claim verdict per prompt.
VERDICTS = {
    "Claude Opus 5": ["Correct", "Correct", "Correct", "Minor error",
                      "Correct", "Minor error", "Correct", "Minor error"],
    "Kimi K3": ["Unsupported", "Correct", "Correct", "Minor error",
                "Unsupported", "Minor error", "Correct", "Minor error"],
}
# Judgment verdicts, prompts 5, 7, 8 only.
JUDGMENT = {
    "Claude Opus 5": {5: "Defensible", 7: "Overstated", 8: "Defensible"},
    "Kimi K3": {5: "Defensible", 7: "Contradicted", 8: "Defensible"},
}
COLOURS = {"Correct": GREEN, "Minor error": AMBER, "Unsupported": CORAL,
           "Incorrect": "#c0392b"}
LABELS = ["1 Games", "2 Top scorer", "3 Margin", "4 Combined",
          "5 Top performer", "6 Quarters", "7 Fair play", "8 Strategy"]


def fig_verdicts(out_dir: str) -> None:
    models = list(VERDICTS)
    fig, ax = plt.subplots(figsize=(10, 3.0))
    for r, m in enumerate(models):
        for c, v in enumerate(VERDICTS[m]):
            ax.add_patch(plt.Rectangle((c, r), 0.94, 0.86,
                                       facecolor=COLOURS[v], alpha=0.85,
                                       edgecolor="white", linewidth=1.5))
            j = JUDGMENT[m].get(c + 1)
            if j:
                ax.text(c + 0.47, r + 0.30, j, ha="center", va="center",
                        fontsize=6.5, color="white", style="italic")
            ax.text(c + 0.47, r + 0.58 if j else r + 0.43, v, ha="center",
                    va="center", fontsize=7, color="white", weight="bold")
    ax.set_xlim(0, 8)
    ax.set_ylim(0, len(models))
    ax.set_xticks([i + 0.47 for i in range(8)])
    ax.set_xticklabels(LABELS, fontsize=8)
    ax.set_yticks([i + 0.43 for i in range(len(models))])
    ax.set_yticklabels(models, fontsize=9)
    ax.invert_yaxis()
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Verdict against ground truth, by prompt\n"
                 "bold = checkable claims, italic = judgment",
                 fontsize=10, loc="left", pad=10)
    ax.legend(handles=[Patch(facecolor=COLOURS[k], label=k) for k in
                       ["Correct", "Minor error", "Unsupported"]],
              loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3,
              frameon=False, fontsize=8)
    save(fig, out_dir, "fig1_verdict_matrix.png")


# ---------------------------------------------------------------------------
# Figure 2: opponent shooting by quarter (shared error, prompt 6)
# ---------------------------------------------------------------------------
def fig_quarters(gt: dict, out_dir: str) -> None:
    qs = gt["q6"]["result"]["quarters"]
    labels = [q["quarter"] for q in qs]
    opp = [100 * q["opp_shot_pct"] for q in qs]
    syr = [100 * q["syr_shot_pct"] for q in qs]

    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    x = range(len(labels))
    w = 0.38
    hi = max(range(len(opp)), key=lambda i: opp[i])
    ax.bar([i - w / 2 for i in x], syr, w, label="Syracuse",
           color=BLUE, alpha=0.9)
    ax.bar([i + w / 2 for i in x], opp, w, label="Opponents",
           color=[CORAL if i == hi else GREY for i in x], alpha=0.9)
    for i, v in enumerate(syr):
        ax.text(i - w / 2, v + 0.6, f"{v:.1f}", ha="center", fontsize=7.5,
                color=INK)
    for i, v in enumerate(opp):
        ax.text(i + w / 2, v + 0.6, f"{v:.1f}", ha="center", fontsize=7.5,
                color=CORAL if i == hi else INK,
                weight="bold" if i == hi else "normal")
    ax.set_xticks(list(x))
    ax.set_xticklabels(labels)
    ax.set_ylabel("shooting %")
    # Headroom so the legend never sits over a bar.
    ax.set_ylim(0, max(opp + syr) * 1.30)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8, loc="upper right", ncol=2)
    # The callout lives in the title block rather than the plot area, which is
    # the only placement guaranteed not to collide with bars or the legend.
    ax.set_title("Shooting percentage by quarter (prompt 6)",
                 fontsize=10, loc="left", pad=22)
    ax.text(0, 1.015, f"both models named Q4 as the opponents' best quarter; "
            f"it is Q{hi + 1} at {opp[hi]:.1f}% (highlighted)",
            transform=ax.transAxes, fontsize=8, color=CORAL, va="bottom")
    save(fig, out_dir, "fig2_shooting_by_quarter.png")


# ---------------------------------------------------------------------------
# Figure 3: fouls per game (prompt 7)
# ---------------------------------------------------------------------------
def fig_fouls(gt: dict, out_dir: str) -> None:
    rows = gt["q7"]["result"]["fouls_per_game_gp10"]
    names = [r["name"] for r in rows]
    vals = [r["fouls_per_game"] for r in rows]
    picks = {"Volpe, Ashlee": BLUE, "Trinkaus, Caroline": CORAL}
    cols = [picks.get(n, GREY) for n in names]

    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    y = range(len(names))
    ax.barh(list(y), vals, color=cols, alpha=0.9, height=0.72)
    for i, (n, v) in enumerate(zip(names, vals)):
        ax.text(v + 0.03, i, f"{v:.3f}", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(list(y))
    ax.set_yticklabels(names, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel("fouls per game")
    ax.set_xlim(0, max(vals) * 1.16)
    ax.xaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    tr = names.index("Trinkaus, Caroline")
    ax.legend(handles=[Patch(facecolor=BLUE, label="Claude pick: Volpe (0 fouls)"),
                       Patch(facecolor=CORAL,
                             label=f"Kimi pick: Trinkaus (rank {tr + 1} of {len(names)})")],
              frameon=False, fontsize=8, loc="upper right",
              bbox_to_anchor=(1.0, 0.99))
    ax.set_title("Fouls per game, players with 10+ games (prompt 7)",
                 fontsize=10, loc="left", pad=8)
    save(fig, out_dir, "fig3_fouls_per_game.png")


# ---------------------------------------------------------------------------
# Figure 4: goals allowed in losses (prompt 8)
# ---------------------------------------------------------------------------
def fig_losses(gt: dict, out_dir: str) -> None:
    r = gt["q8"]["result"]
    diag = r["loss_diagnosis"]
    avg = r["goals_against_per_game"]
    names = [f"{d['opponent']}\n{d['goals_for']}-{d['goals_against']}"
             for d in diag]
    ga = [d["goals_against"] for d in diag]
    held = [d["defense_held"] for d in diag]

    fig, ax = plt.subplots(figsize=(8.4, 4.0))
    cols = [GREEN if h else GREY for h in held]
    # The loss both models misread is the one that sits just above the average:
    # among the games where the defence did not hold, the lowest goals allowed.
    # Found from the data rather than by opponent name, which is upper-cased for
    # home games and would not match a literal string.
    above = [i for i, d in enumerate(diag) if not d["defense_held"]]
    mary = min(above, key=lambda i: ga[i]) if above else None
    if mary is not None:
        cols[mary] = CORAL
    ax.bar(range(len(ga)), ga, color=cols, alpha=0.9, width=0.62)
    ax.axhline(avg, color=INK, lw=1.3, ls="--")
    for i, v in enumerate(ga):
        ax.text(i, v + 0.25, str(v), ha="center", fontsize=8, color=INK)
    # The callout goes in the title block rather than the plot area. A leader
    # arrow would have to cross three bars to reach the highlighted one, and
    # matplotlib counts the arrow as part of the text extent, so it collides
    # with the value labels it passes.
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(names, fontsize=7.5)
    ax.set_ylabel("goals allowed")
    ax.set_ylim(0, max(ga) + 4)
    ax.yaxis.grid(True, color=GRID)
    ax.set_axisbelow(True)
    # The average line is labelled in the legend rather than in the plot area:
    # at y=8.10 there is no horizontal span clear of all six bars.
    ax.legend(handles=[Line2D([0], [0], color=INK, lw=1.3, ls="--",
                              label=f"season average allowed ({avg:.2f})"),
                       Patch(facecolor=GREEN, label="at or below average (defense held)"),
                       Patch(facecolor=GREY, label="above average"),
                       Patch(facecolor=CORAL, label="misclassified by both models")],
              frameon=False, fontsize=8, ncol=2, loc="upper center",
              bbox_to_anchor=(0.5, -0.22))
    ax.set_title("Goals allowed in the six losses (prompt 8)",
                 fontsize=10, loc="left", pad=22)
    if mary is not None:
        ax.text(0, 1.015, f"{diag[mary]['opponent'].title()} conceded "
                f"{ga[mary]}, above the average; both models counted it as a "
                "game the defense won", transform=ax.transAxes, fontsize=8,
                color=CORAL, va="bottom")
    save(fig, out_dir, "fig4_goals_allowed_in_losses.png")


def main() -> int:
    src = sys.argv[1] if len(sys.argv) > 1 else "ground_truth.json"
    out = sys.argv[2] if len(sys.argv) > 2 else "figures"
    if not os.path.exists(src):
        sys.exit(f"{src} not found. Run lacrosse_ground_truth.py --json first.")
    os.makedirs(out, exist_ok=True)
    gt = json.load(open(src, encoding="utf-8"))
    print(f"reading {src}")
    fig_verdicts(out)
    fig_quarters(gt, out)
    fig_fouls(gt, out)
    fig_losses(gt, out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
