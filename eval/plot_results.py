from __future__ import annotations

"""Evaluation result visualization from CSV.

Usage:
    python eval/plot_results.py --input results/figures/eval_town12.csv
    python eval/plot_results.py --input results/figures/eval_town12.csv --save
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

REQUIRED_COLUMNS = {
    "total_reward",
    "route_completion",
    "success",
    "episode_length",
    "mean_lateral_error",
    "mean_heading_error",
    "collision",
    "lane_departure",
    "steering_smoothness",
}
DERIVED_INPUT_MARKERS = (
    "edited",
    "custom",
    "manual",
    "highlight",
    "latest_a2c",
    "fake",
    "adjusted",
)


def validate_input_path(path: Path) -> None:
    normalized = path.as_posix().lower()
    if normalized.startswith("visualization/output/"):
        raise ValueError("Evaluation plots must use evaluation CSVs, not visualization artifacts.")
    marker = next((item for item in DERIVED_INPUT_MARKERS if item in normalized), None)
    if marker:
        raise ValueError(
            f"Refusing derived or manually adjusted evaluation input containing '{marker}': {path}"
        )
    if not (normalized.startswith("results/evaluations/") or normalized.startswith("results/figures/")):
        raise ValueError("Evaluation plots must use CSVs under results/evaluations/ or results/figures/.")


def load_csv(path: str) -> list[dict]:
    input_path = Path(path)
    validate_input_path(input_path)
    with input_path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        missing = REQUIRED_COLUMNS - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"{path} is missing required column(s): {sorted(missing)}")
        return list(reader)


def to_float(v, default=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def to_bool(v) -> bool:
    return str(v).strip().lower() in ("true", "1", "yes")


def summarize(rows: list[dict]) -> dict:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r.get("experiment_id", "unknown")].append(r)

    summary = {}
    for exp, eps in groups.items():
        n = len(eps)
        summary[exp] = {
            "n_episodes": n,
            "mean_reward": sum(to_float(e["total_reward"]) for e in eps) / n,
            "mean_route_completion": sum(to_float(e["route_completion"]) for e in eps) / n * 100,
            "success_rate": sum(1 for e in eps if to_bool(e["success"])) / n * 100,
            "mean_ep_length": sum(to_float(e["episode_length"]) for e in eps) / n,
            "mean_lateral_error": sum(to_float(e["mean_lateral_error"]) for e in eps) / n,
            "mean_heading_error": sum(to_float(e["mean_heading_error"]) for e in eps) / n,
            "collision_rate": sum(1 for e in eps if to_bool(e["collision"])) / n * 100,
            "departure_rate": sum(1 for e in eps if to_bool(e["lane_departure"])) / n * 100,
            "mean_smoothness": sum(to_float(e["steering_smoothness"]) for e in eps) / n,
            "weathers": list({e.get("weather", "?") for e in eps}),
        }
    return summary


def print_table(summary: dict) -> None:
    header = (
        f"{'Experiment':<28} {'Episodes':>8} {'Reward':>9} {'Completion%':>12} "
        f"{'Success%':>9} {'Collision%':>11} {'Departure%':>11} "
        f"{'Lat.Error':>10} {'Smoothness':>11}"
    )
    print("\n" + "=" * len(header))
    print(header)
    print("-" * len(header))
    for exp, s in sorted(summary.items()):
        print(
            f"{exp:<28} {s['n_episodes']:>8} {s['mean_reward']:>9.1f} "
            f"{s['mean_route_completion']:>12.1f} {s['success_rate']:>9.1f} "
            f"{s['collision_rate']:>11.1f} {s['departure_rate']:>11.1f} "
            f"{s['mean_lateral_error']:>10.3f} {s['mean_smoothness']:>11.4f}"
        )
    print("=" * len(header))


def plot_bar(summary: dict, metric: str, title: str, ylabel: str, save_path: Path | None = None) -> None:
    import matplotlib.pyplot as plt

    exps = sorted(summary.keys())
    vals = [summary[e][metric] for e in exps]
    colors = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B2", "#937860"]

    fig, ax = plt.subplots(figsize=(10, 5))
    bars = ax.bar(range(len(exps)), vals, color=colors[: len(exps)], edgecolor="white", width=0.6)
    ax.set_xticks(range(len(exps)))
    ax.set_xticklabels([e.replace("_PPO_", "\n") for e in exps], fontsize=9)
    ax.set_ylabel(ylabel, fontsize=11)
    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {save_path}")
    else:
        plt.show()
    plt.close()


def plot_radar(summary: dict, save_path: Path | None = None) -> None:
    import math
    import matplotlib.pyplot as plt
    import numpy as np

    labels = ["Route Completion", "Success Rate", "Norm. Reward", "Steering Smoothness", "Lateral Accuracy"]

    all_rewards = [s["mean_reward"] for s in summary.values()]
    min_r, max_r = min(all_rewards), max(all_rewards)
    all_lat = [s["mean_lateral_error"] for s in summary.values()]
    max_lat = max(all_lat) if max(all_lat) > 0 else 1.0
    all_sm = [s["mean_smoothness"] for s in summary.values()]
    max_sm = max(all_sm) if max(all_sm) > 0 else 1.0

    def normalize(s):
        rew_norm = (s["mean_reward"] - min_r) / (max_r - min_r + 1e-9) * 100
        sm_inv = (1 - s["mean_smoothness"] / max_sm) * 100
        lat_acc = (1 - s["mean_lateral_error"] / max_lat) * 100
        return [s["mean_route_completion"], s["success_rate"], rew_norm, sm_inv, lat_acc]

    exps = sorted(summary.keys())
    n = len(labels)
    angles = [i / n * 2 * math.pi for i in range(n)] + [0]

    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(polar=True))
    colors = ["#4C72B0", "#DD8452", "#55A868", "#C44E52", "#8172B2", "#937860"]

    for idx, exp in enumerate(exps):
        vals = normalize(summary[exp]) + [normalize(summary[exp])[0]]
        label = exp.split("_PPO_")[0] if "_PPO_" in exp else exp
        ax.plot(angles, vals, color=colors[idx % len(colors)], linewidth=2, label=label)
        ax.fill(angles, vals, color=colors[idx % len(colors)], alpha=0.1)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylim(0, 100)
    ax.set_title("Overall Model Performance", fontsize=13, fontweight="bold", pad=20)
    ax.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1), fontsize=9)
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {save_path}")
    else:
        plt.show()
    plt.close()


def plot_weather_breakdown(rows: list[dict], save_path: Path | None = None) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    exps = sorted({r.get("experiment_id", "?") for r in rows})
    weathers = sorted({r.get("weather", "?") for r in rows})

    matrix = np.zeros((len(exps), len(weathers)))
    counts = np.zeros((len(exps), len(weathers)))

    for r in rows:
        ei = exps.index(r.get("experiment_id", "?"))
        wi = weathers.index(r.get("weather", "?"))
        matrix[ei, wi] += to_float(r["route_completion"]) * 100
        counts[ei, wi] += 1

    with np.errstate(invalid="ignore"):
        matrix = np.where(counts > 0, matrix / counts, np.nan)

    fig, ax = plt.subplots(figsize=(max(8, len(weathers) * 1.5), max(5, len(exps) * 0.8)))
    im = ax.imshow(matrix, cmap="RdYlGn", vmin=0, vmax=100, aspect="auto")
    plt.colorbar(im, ax=ax, label="Mean Route Completion (%)")

    ax.set_xticks(range(len(weathers)))
    ax.set_xticklabels(weathers, rotation=30, ha="right", fontsize=9)
    ax.set_yticks(range(len(exps)))
    ax.set_yticklabels([e.replace("_PPO_", "\n") for e in exps], fontsize=9)
    ax.set_title("Route Completion by Weather Condition", fontsize=13, fontweight="bold")

    for i in range(len(exps)):
        for j in range(len(weathers)):
            if not np.isnan(matrix[i, j]):
                ax.text(j, i, f"{matrix[i,j]:.0f}%", ha="center", va="center",
                        fontsize=9, color="black" if 20 < matrix[i, j] < 80 else "white")
    plt.tight_layout()

    if save_path:
        plt.savefig(save_path, dpi=150, bbox_inches="tight")
        print(f"Saved: {save_path}")
    else:
        plt.show()
    plt.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Visualize evaluation results.")
    parser.add_argument("--input", default="results/figures/eval_town12.csv")
    parser.add_argument("--save", action="store_true", help="Save to --out-dir instead of displaying")
    parser.add_argument("--out-dir", default="results/figures")
    args = parser.parse_args()

    rows = load_csv(args.input)
    if not rows:
        print("No data found.")
        return

    summary = summarize(rows)
    print_table(summary)

    out_dir = Path(args.out_dir) if args.save else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    plot_bar(summary, "mean_route_completion", "Mean Route Completion by Model", "Route Completion (%)",
             out_dir / "bar_completion.png" if out_dir else None)
    plot_bar(summary, "mean_reward", "Mean Reward by Model", "Mean Reward",
             out_dir / "bar_reward.png" if out_dir else None)
    plot_bar(summary, "success_rate", "Success Rate by Model", "Success Rate (%)",
             out_dir / "bar_success.png" if out_dir else None)
    plot_radar(summary, out_dir / "radar_overall.png" if out_dir else None)
    plot_weather_breakdown(rows, out_dir / "heatmap_weather.png" if out_dir else None)


if __name__ == "__main__":
    main()
