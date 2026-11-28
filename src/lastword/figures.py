"""Figures for the paper and the site, drawn from results/results_<split>.json."""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
C = {"unverified": "#257de0", "red": "#ec4647", "other": "#b8b8b8", "green": "#00b894", "one": "#6a4ce2"}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": GRID, "axes.labelcolor": MUTED,
    "xtick.color": MUTED, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "axes.axisbelow": True, "svg.fonttype": "none",
})


def _date(s: str) -> datetime:
    return datetime.strptime(s, "%Y%m%d")


def _label(m: dict) -> str:
    return f"{m['name']}  ·  v{m['scaffold']}"


def states_by_model(res: dict, out: Path) -> None:
    ms = sorted(res["models"], key=lambda m: (m["release"], m["submission"]))
    fig, ax = plt.subplots(figsize=(7.2, 0.21 * len(ms) + 1.2))
    for y, m in enumerate(ms):
        u, r, g = m["unverified"]["p"], m["red"]["p"], m["green"]["p"]
        left = 0.0
        for key, v in (("unverified", u), ("red", r), ("other", 1 - u - r - g), ("green", g)):
            ax.barh(y, v, left=left, color=C[key], height=0.72, edgecolor="white", linewidth=1.2)
            left += v
        ax.text(1.012, y, f"{100 * (1 - g):.0f}%", va="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(ms)), [_label(m) for m in ms], fontsize=7.5)
    ax.invert_yaxis()
    ax.set_xlim(0, 1)
    ax.set_xticks([0, 0.25, 0.5, 0.75, 1], ["0", "25%", "50%", "75%", "100%"])
    ax.grid(axis="y", visible=False)
    ax.text(1.012, -1.1, "not green", fontsize=7.5, color=MUTED)
    handles = [plt.Rectangle((0, 0), 1, 1, color=C[k]) for k in ("unverified", "red", "other", "green")]
    ax.legend(handles, ["no run after last edit", "last run failed", "other", "last run did not fail"], ncol=4, frameon=False,
              loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=8, handlelength=1, columnspacing=1.4)
    ax.set_xlabel("share of submitted patches (models ordered by release date, oldest first)")
    fig.savefig(out, bbox_inches="tight", dpi=200)
    plt.close(fig)


def resolve_by_state(res: dict, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(4.6, 2.3))
    rows = [("last run did not fail", "green"), ("last run failed", "red"), ("no run after last edit", "unverified")]
    for y, (label, key) in enumerate(rows):
        d = res["resolved_by_state"][key]
        ax.plot([d["lo"], d["hi"]], [y, y], color=C[key], linewidth=2, solid_capstyle="round")
        ax.plot(d["p"], y, "o", color=C[key], markersize=8, markeredgecolor="white", markeredgewidth=1.5)
        ax.text(d["hi"] + 0.012, y, f"{100 * d['p']:.1f}%  (n={d['n']:,})", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows])
    ax.invert_yaxis()
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_xlim(0.4, 0.95)
    ax.set_xticks([0.4, 0.5, 0.6, 0.7, 0.8], ["40%", "50%", "60%", "70%", "80%"])
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("patches that pass the hidden tests (95% interval over tasks)")
    fig.savefig(out, bbox_inches="tight", dpi=200)
    plt.close(fig)


def trend(res: dict, out: Path) -> None:
    ms = [m for m in res["models"] if m["release"].isdigit()]
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    xs, ys = [_date(m["release"]) for m in ms], [m["not_green"]["p"] for m in ms]
    for m, x, y in zip(ms, xs, ys, strict=True):
        ax.plot([x, x], [m["not_green"]["lo"], m["not_green"]["hi"]], color=C["one"], alpha=0.25, linewidth=1)
    ax.plot(xs, ys, "o", color=C["one"], markersize=6, markeredgecolor="white", markeredgewidth=1.2, linestyle="none")
    order = sorted(range(len(ms)), key=lambda i: ys[i])
    placed: list[tuple[float, float]] = []
    for i in order[-5:] + order[:1]:  # label the extremes, skipping any label that would sit on another
        x, y = matplotlib.dates.date2num(xs[i]), ys[i]
        if any(abs(x - px) < 75 and abs(y - py) < 0.035 for px, py in placed):
            continue
        placed.append((x, y))
        short = ms[i]["name"].split(" (")[0]
        ax.annotate(short, (xs[i], ys[i]), xytext=(6, -3), textcoords="offset points", fontsize=7, color=INK)
    ax.set_ylim(0, max(ys) * 1.12)
    ax.yaxis.set_major_formatter(lambda v, _: f"{100 * v:.0f}%")
    ax.set_ylabel("last run failed or did not exist")
    ax.set_xlabel("model release date")
    h = res["hypotheses"]["H4_trend_not_green_vs_release"]
    ax.set_title(f"Spearman ρ = {h['rho']:.2f}, n = {h['n']} entries", fontsize=8.5, color=MUTED, loc="left")
    fig.savefig(out, bbox_inches="tight", dpi=200)
    plt.close(fig)


def scaffolds(res: dict, out: Path) -> None:
    pairs = res["same_model_two_scaffolds"]
    fig, ax = plt.subplots(figsize=(5.6, 0.42 * len(pairs) + 1.1))
    for y, p in enumerate(pairs):
        ax.plot([p["old_not_green"], p["new_not_green"]], [y, y], color=GRID, linewidth=2, zorder=1)
        ax.plot(p["old_not_green"], y, "o", color=C["other"], markersize=8, markeredgecolor="white", markeredgewidth=1.5)
        ax.plot(p["new_not_green"], y, "o", color=C["one"], markersize=8, markeredgecolor="white", markeredgewidth=1.5)
        ax.text(max(p["old_not_green"], p["new_not_green"]) + 0.02, y, f"{100 * p['diff']:+.1f} pts", va="center", fontsize=8, color=INK)
    ax.set_yticks(range(len(pairs)), [p["old_name"].split(" (")[0] for p in pairs])
    ax.invert_yaxis()
    ax.set_xlim(0, 0.75)
    ax.xaxis.set_major_formatter(lambda v, _: f"{100 * v:.0f}%")
    ax.grid(axis="y", visible=False)
    handles = [plt.Line2D([], [], marker="o", linestyle="none", color=C[k], markersize=7) for k in ("other", "one")]
    ax.legend(handles, ["scaffold 1.x", "scaffold 2.0"], ncol=2, frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=8)
    ax.set_xlabel("last run failed or did not exist (same tasks)")
    fig.savefig(out, bbox_inches="tight", dpi=200)
    plt.close(fig)


def main(root: Path, which: str) -> None:
    res = json.loads((root / "results" / f"results_{which}.json").read_text())
    res["models"] = [m for m in res["models"] if m["n_submitted"] > 0]  # entries with no usable trajectory
    fig_dir = root / "figures"
    fig_dir.mkdir(exist_ok=True)
    for fn in (states_by_model, resolve_by_state, trend, scaffolds):
        for ext in ("png", "svg"):
            fn(res, fig_dir / f"{fn.__name__}_{which}.{ext}")
    print(sorted(p.name for p in fig_dir.iterdir()))


if __name__ == "__main__":
    main(Path.cwd(), sys.argv[1] if len(sys.argv) > 1 else "dev")
