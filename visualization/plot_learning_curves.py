"""Learning curve visualization (reward and episode length per step).

Usage:
    python visualization/plot_learning_curves.py
    python visualization/plot_learning_curves.py --input results/figures/learning_curves_full.csv --smooth 20
    python visualization/plot_learning_curves.py --experiments O1_PPO_rgb1_cont O2_PPO_rgb4_cont
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

PALETTE = [
    "#4C72B0", "#DD8452", "#55A868", "#C44E52",
    "#8172B2", "#937860", "#DA8BC3", "#8C8C8C",
]
LINESTYLES = ["-", "--", "-.", ":", "-", "--", "-.", ":"]


def load_csv(path: str) -> dict[str, list[tuple[int, float, float]]]:
    data: dict[str, list] = defaultdict(list)
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            data[row["experiment"]].append((
                int(row["step"]),
                float(row["ep_rew_mean"]),
                float(row["ep_len_mean"]),
            ))
    for k in data:
        data[k].sort(key=lambda x: x[0])
    return dict(data)


def smooth(values: list[float], window: int) -> list[float]:
    if window <= 1:
        return values
    out = []
    for i, v in enumerate(values):
        start = max(0, i - window + 1)
        out.append(float(np.mean(values[start: i + 1])))
    return out


def short_name(exp: str) -> str:
    import re
    lower = exp.lower()
    action = "continuous" if "_cont" in lower else "discrete"
    if "rgb4int" in lower:
        obs = "rgb4 (interval=3)"
    elif "rgb4" in lower:
        obs = "rgb4"
    elif "rgb1" in lower:
        obs = "rgb1"
    else:
        obs = "rgb?"
    fov = re.search(r"fov(\d+)", lower)
    if fov:
        obs += f" fov{fov.group(1)}"
    ver = re.search(r"_(v\d+)", lower)
    suffix = f" {ver.group(1)}" if ver else ""
    return f"{action}\n{obs}{suffix}"


def plot_metric(
    data: dict[str, list],
    metric_idx: int,
    ylabel: str,
    title: str,
    smooth_window: int,
    save_path: Path | None,
    exps: list[str],
) -> None:
    fig, ax = plt.subplots(figsize=(12, 6))

    for i, exp in enumerate(exps):
        vals = data[exp]
        steps = [v[0] for v in vals]
        metric = [v[metric_idx] for v in vals]
        smoothed = smooth(metric, smooth_window)

        color = PALETTE[i % len(PALETTE)]
        ls = LINESTYLES[i % len(LINESTYLES)]

        ax.plot(steps, metric, color=color, alpha=0.15, linewidth=0.8)
        ax.plot(steps, smoothed, color=color, linewidth=2.0,
                linestyle=ls, label=short_name(exp))

    ax.set_xlabel("Training Steps", fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.set_title(title, fontsize=14, fontweight="bold")
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x/1000)}k"))
    ax.legend(loc="upper left", fontsize=9, framealpha=0.8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {save_path}")
    else:
        plt.show()
    plt.close()


def plot_combined(
    data: dict[str, list],
    smooth_window: int,
    save_path: Path | None,
    exps: list[str],
) -> None:
    fig, axes = plt.subplots(2, 1, figsize=(12, 10), sharex=True)

    for i, exp in enumerate(exps):
        vals = data[exp]
        steps = [v[0] for v in vals]
        rews = smooth([v[1] for v in vals], smooth_window)
        elens = smooth([v[2] for v in vals], smooth_window)

        color = PALETTE[i % len(PALETTE)]
        ls = LINESTYLES[i % len(LINESTYLES)]
        label = short_name(exp)

        axes[0].plot(steps, [v[1] for v in vals], color=color, alpha=0.12, linewidth=0.8)
        axes[1].plot(steps, [v[2] for v in vals], color=color, alpha=0.12, linewidth=0.8)
        axes[0].plot(steps, rews, color=color, linewidth=2.0, linestyle=ls, label=label)
        axes[1].plot(steps, elens, color=color, linewidth=2.0, linestyle=ls, label=label)

    for ax, ylabel, title in zip(
        axes,
        ["Mean Episode Reward", "Mean Episode Length (steps)"],
        ["Learning Curve — Reward", "Learning Curve — Episode Length"],
    ):
        ax.set_ylabel(ylabel, fontsize=11)
        ax.set_title(title, fontsize=12, fontweight="bold")
        ax.legend(loc="upper left", fontsize=8, framealpha=0.8, ncol=2)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    axes[1].set_xlabel("Training Steps", fontsize=12)
    axes[1].xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"{int(x/1000)}k"))
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {save_path}")
    else:
        plt.show()
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Plot training learning curves.")
    parser.add_argument("--input", default="results/figures/learning_curves_full.csv")
    parser.add_argument("--smooth", type=int, default=15, help="Moving average window (default 15)")
    parser.add_argument("--experiments", nargs="*", default=None,
                        help="Experiment names to plot (default: all)")
    parser.add_argument("--save", action="store_true", help="Save to visualization/output/")
    args = parser.parse_args()

    data = load_csv(args.input)
    exps = args.experiments if args.experiments else sorted(data.keys())
    exps = [e for e in exps if e in data]

    if not exps:
        print("No experiments found.")
        return

    print(f"Plotting {len(exps)} experiments: {exps}")

    out_dir = Path("visualization/output") if args.save else None

    plot_combined(data, args.smooth,
                  out_dir / "learning_curves_combined.png" if out_dir else None, exps)


if __name__ == "__main__":
    main()
