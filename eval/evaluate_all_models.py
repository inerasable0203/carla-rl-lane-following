from __future__ import annotations

import argparse
import csv
import json
import math
import sys
import time
import traceback
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from stable_baselines3 import A2C, DDPG, DQN, PPO, TD3

from carla_env import CarlaLaneFollowingEnv
from carla_env.config import deep_update, load_config


ALGO_MAP = {"PPO": PPO, "DDPG": DDPG, "TD3": TD3, "DQN": DQN, "A2C": A2C}
SPLIT_CONFIGS = {
    "seen": "configs/eval_seen.yaml",
    "unseen_weather": "configs/eval_unseen_weather.yaml",
    "unseen_route": "configs/eval_unseen_route.yaml",
    "unseen_town": "configs/eval_unseen_town.yaml",
}
SPLIT_ORDER = ["seen", "unseen_weather", "unseen_route", "unseen_town"]
UNSEEN_TOWN_STREAMING_AREA_M = 600.0
REQUIRED_MODEL_ROOT = "results/completed/required_models"


@dataclass(frozen=True)
class ModelSpec:
    model_id: str
    display_name: str
    algorithm: str
    action_mode: str
    model_path: str
    config_path: str
    checkpoint_label: str = "selected"


def required_model_file(model_id: str, filename: str) -> str:
    return f"{REQUIRED_MODEL_ROOT}/{model_id}/{filename}"


MODEL_SPECS: list[ModelSpec] = [
    ModelSpec(
        model_id="O1_PPO_rgb1_cont",
        display_name="O1_PPO_rgb1_cont",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("O1_PPO_rgb1_cont", "final.zip"),
        config_path=required_model_file("O1_PPO_rgb1_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="O2_PPO_rgb4_cont",
        display_name="O2_PPO_rgb4_cont",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("O2_PPO_rgb4_cont", "final.zip"),
        config_path=required_model_file("O2_PPO_rgb4_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="O3_PPO_rgb4_cont_fov70",
        display_name="O3_PPO_rgb4_cont_fov70",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("O3_PPO_rgb4_cont_fov70", "final.zip"),
        config_path=required_model_file("O3_PPO_rgb4_cont_fov70", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="O4_PPO_rgb4_cont_fov110",
        display_name="O4_PPO_rgb4_cont_fov110",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("O4_PPO_rgb4_cont_fov110", "final.zip"),
        config_path=required_model_file("O4_PPO_rgb4_cont_fov110", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="C0_PPO_rgb1_cont",
        display_name="C0_PPO_rgb1_cont",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("C0_PPO_rgb1_cont", "final.zip"),
        config_path=required_model_file("C0_PPO_rgb1_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="C1_DDPG_rgb4_cont",
        display_name="C1_DDPG_rgb4_cont",
        algorithm="DDPG",
        action_mode="continuous",
        model_path=required_model_file("C1_DDPG_rgb4_cont", "final.zip"),
        config_path=required_model_file("C1_DDPG_rgb4_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="C2_TD3_rgb4_cont",
        display_name="C2_TD3_rgb4_cont",
        algorithm="TD3",
        action_mode="continuous",
        model_path=required_model_file("C2_TD3_rgb4_cont", "final.zip"),
        config_path=required_model_file("C2_TD3_rgb4_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="C3_PPO_rgb4_cont",
        display_name="C3_PPO_rgb4_cont",
        algorithm="PPO",
        action_mode="continuous",
        model_path=required_model_file("C3_PPO_rgb4_cont", "final.zip"),
        config_path=required_model_file("C3_PPO_rgb4_cont", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="D0_PPO_rgb1_disc11",
        display_name="D0_PPO_rgb1_disc11",
        algorithm="PPO",
        action_mode="discrete",
        model_path=required_model_file("D0_PPO_rgb1_disc11", "final.zip"),
        config_path=required_model_file("D0_PPO_rgb1_disc11", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="D1_DQN_rgb4_disc11",
        display_name="D1_DQN_rgb4_disc11",
        algorithm="DQN",
        action_mode="discrete",
        model_path=required_model_file("D1_DQN_rgb4_disc11", "final.zip"),
        config_path=required_model_file("D1_DQN_rgb4_disc11", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="D2_A2C_rgb4_disc11",
        display_name="D2_A2C_rgb4_disc11",
        algorithm="A2C",
        action_mode="discrete",
        model_path=required_model_file("D2_A2C_rgb4_disc11", "final.zip"),
        config_path=required_model_file("D2_A2C_rgb4_disc11", "config.yaml"),
        checkpoint_label="final",
    ),
    ModelSpec(
        model_id="D3_PPO_rgb4_disc11",
        display_name="D3_PPO_rgb4_disc11",
        algorithm="PPO",
        action_mode="discrete",
        model_path=required_model_file("D3_PPO_rgb4_disc11", "final.zip"),
        config_path=required_model_file("D3_PPO_rgb4_disc11", "config.yaml"),
        checkpoint_label="final",
    ),
]


EPISODE_FIELDS = [
    "model_id",
    "display_name",
    "algorithm",
    "action_space",
    "checkpoint_label",
    "model_path",
    "split",
    "episode",
    "total_reward",
    "episode_length",
    "episode_steps",
    "max_steps",
    "max_length_progress",
    "step_completion",
    "step_completion_pct",
    "max_length_progress_pct",
    "route_completion",
    "success",
    "termination_reason",
    "collision",
    "lane_departure",
    "wrong_heading",
    "timeout",
    "stuck",
    "mean_lateral_error",
    "max_lateral_error",
    "mean_heading_error",
    "mean_abs_steer",
    "mean_abs_steer_delta",
    "steering_smoothness",
    "route_id",
    "observation_type",
    "town",
    "weather",
    "seed",
    "episode_time_sec",
    "fps",
    "fps_or_iter_speed",
    "started_at",
    "finished_at",
]


def read_raw_yaml(path: str | Path) -> dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}


def split_override(path: str | Path) -> dict[str, Any]:
    raw = read_raw_yaml(path)
    # Do not load the split config include here. The model config must keep its
    # observation shape, camera FOV, action mode, and reward settings.
    return {
        key: raw[key]
        for key in ("carla", "route", "evaluation", "termination", "env")
        if key in raw
    }


def build_eval_config(model: ModelSpec, split: str) -> dict[str, Any]:
    config = load_config(model.config_path)
    config = deep_update(config, split_override(SPLIT_CONFIGS[split]))
    config.setdefault("env", {})["action_mode"] = model.action_mode
    config.setdefault("evaluation", {})["condition"] = split
    if config.get("carla", {}).get("weather"):
        config.setdefault("weather", {})["train_pool"] = []
    config.setdefault("route", {})["spawn_config_file"] = None
    if config.get("route", {}).get("route_id"):
        config.setdefault("env", {})["spawn_switch_every_steps"] = 0
    if split == "unseen_town":
        carla_config = config.setdefault("carla", {})
        carla_config["tile_stream_distance"] = UNSEEN_TOWN_STREAMING_AREA_M
        carla_config["actor_active_distance"] = UNSEEN_TOWN_STREAMING_AREA_M
    return config


def observation_label(config: dict[str, Any]) -> str:
    obs_cfg = config.get("observation", {})
    return (
        f"{obs_cfg.get('type', 'rgb')}"
        f"_k{obs_cfg.get('frame_stack', 1)}"
        f"_iv{obs_cfg.get('frame_interval', 1)}"
        f"_fov{config.get('camera', {}).get('fov', 90)}"
    )


def append_csv(path: Path, row: dict[str, Any], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    file_exists = path.exists()
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow({key: row.get(key, "") for key in fieldnames})
        file.flush()


def read_csv_rows(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as file:
        return list(csv.DictReader(file))


def completed_episode_indices(path: Path) -> set[int]:
    completed = set()
    for row in read_csv_rows(path):
        try:
            completed.add(int(row["episode"]))
        except (KeyError, TypeError, ValueError):
            continue
    return completed


def to_float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def to_bool(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes"}


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def std(values: list[float]) -> float:
    if len(values) < 2:
        return 0.0
    avg = mean(values)
    return math.sqrt(sum((value - avg) ** 2 for value in values) / (len(values) - 1))


def corrected_double_capped_pct(value: float) -> float:
    return min(max(value * 2.0, 0.0), 100.0)


def collect_episode_csvs(output_dir: Path) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for path in sorted((output_dir / "episodes").glob("*.csv")):
        rows.extend(read_csv_rows(path))
    return rows


def write_all_episodes(output_dir: Path, rows: list[dict[str, str]]) -> Path:
    path = output_dir / "episodes_all.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=EPISODE_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row.get(key, "") for key in EPISODE_FIELDS})
    return path


def summarize_rows(output_dir: Path, rows: list[dict[str, str]]) -> Path:
    summary_fields = [
        "model_id",
        "display_name",
        "algorithm",
        "action_space",
        "checkpoint_label",
        "split",
        "episodes",
        "mean_reward",
        "std_reward",
        "mean_ep_length",
        "std_ep_length",
        "mean_route_completion",
        "mean_route_completion_pct",
        "mean_max_length_progress_pct",
        "success_rate",
        "success_rate_pct",
        "dominant_termination",
        "dominant_termination_rate",
        "collision_rate",
        "lane_departure_rate",
        "timeout_rate",
        "mean_lateral_error",
        "mean_heading_error",
        "mean_abs_steer_delta",
        "mean_fps",
    ]
    grouped: dict[tuple[str, str], list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped[(row.get("model_id", ""), row.get("split", ""))].append(row)

    path = output_dir / "summary_by_model_split.csv"
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=summary_fields)
        writer.writeheader()
        for (model_id, split), group in sorted(grouped.items()):
            rewards = [to_float(row.get("total_reward")) for row in group]
            lengths = [to_float(row.get("episode_length")) for row in group]
            completions = [to_float(row.get("route_completion")) for row in group]
            step_progress_pct = [
                corrected_double_capped_pct(to_float(row.get("step_completion")) * 100.0)
                for row in group
            ]
            route_completion_pct = corrected_double_capped_pct(mean(completions) * 100.0)
            reasons = [row.get("termination_reason") or "unknown" for row in group]
            reason_counts = Counter(reasons)
            dominant_reason, dominant_count = reason_counts.most_common(1)[0]
            n = len(group)
            writer.writerow({
                "model_id": model_id,
                "display_name": group[0].get("display_name", model_id),
                "algorithm": group[0].get("algorithm", ""),
                "action_space": group[0].get("action_space", ""),
                "checkpoint_label": group[0].get("checkpoint_label", ""),
                "split": split,
                "episodes": n,
                "mean_reward": mean(rewards),
                "std_reward": std(rewards),
                "mean_ep_length": mean(lengths),
                "std_ep_length": std(lengths),
                "mean_route_completion": mean(completions),
                "mean_route_completion_pct": route_completion_pct,
                "mean_max_length_progress_pct": mean(step_progress_pct),
                "success_rate": mean([1.0 if to_bool(row.get("success")) else 0.0 for row in group]),
                "success_rate_pct": mean([100.0 if to_bool(row.get("success")) else 0.0 for row in group]),
                "dominant_termination": dominant_reason,
                "dominant_termination_rate": dominant_count / n,
                "collision_rate": mean([1.0 if to_bool(row.get("collision")) else 0.0 for row in group]),
                "lane_departure_rate": mean([1.0 if to_bool(row.get("lane_departure")) else 0.0 for row in group]),
                "timeout_rate": mean([1.0 if to_bool(row.get("timeout")) else 0.0 for row in group]),
                "mean_lateral_error": mean([to_float(row.get("mean_lateral_error")) for row in group]),
                "mean_heading_error": mean([to_float(row.get("mean_heading_error")) for row in group]),
                "mean_abs_steer_delta": mean([to_float(row.get("mean_abs_steer_delta")) for row in group]),
                "mean_fps": mean([to_float(row.get("fps")) for row in group]),
            })
    return path


def plot_heatmap(
    summary_csv: Path,
    out_dir: Path,
    metric: str,
    title: str,
    colorbar_label: str,
    fmt: str = ".1f",
    cmap: str = "viridis",
) -> None:
    import matplotlib.pyplot as plt
    import numpy as np

    rows = read_csv_rows(summary_csv)
    if not rows:
        return

    models = [model.display_name for model in MODEL_SPECS]
    splits = SPLIT_ORDER
    matrix = np.full((len(models), len(splits)), np.nan)
    lookup = {(row["display_name"], row["split"]): row for row in rows}
    for row_idx, model_name in enumerate(models):
        for col_idx, split in enumerate(splits):
            row = lookup.get((model_name, split))
            if row:
                matrix[row_idx, col_idx] = to_float(row.get(metric), float("nan"))

    fig, ax = plt.subplots(figsize=(10, max(5, len(models) * 0.45)))
    im = ax.imshow(matrix, aspect="auto", cmap=cmap)
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(colorbar_label)
    ax.set_xticks(range(len(splits)))
    ax.set_xticklabels(splits, rotation=25, ha="right")
    ax.set_yticks(range(len(models)))
    ax.set_yticklabels(models)
    ax.set_title(title)

    for i in range(len(models)):
        for j in range(len(splits)):
            value = matrix[i, j]
            if not np.isnan(value):
                ax.text(j, i, format(value, fmt), ha="center", va="center", fontsize=8)

    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / f"heatmap_{metric}.png", dpi=170)
    plt.close(fig)


def plot_termination_heatmap(summary_csv: Path, out_dir: Path) -> None:
    import matplotlib.pyplot as plt
    import numpy as np
    from matplotlib.colors import ListedColormap

    rows = read_csv_rows(summary_csv)
    if not rows:
        return

    reason_codes = {
        "success": 0,
        "lane_departure": 1,
        "collision": 2,
        "wrong_heading": 3,
        "timeout": 4,
        "stuck": 5,
        "unknown": 6,
    }
    colors = ["#2ca02c", "#d62728", "#7f7f7f", "#ff7f0e", "#1f77b4", "#9467bd", "#dddddd"]
    models = [model.display_name for model in MODEL_SPECS]
    splits = SPLIT_ORDER
    matrix = np.full((len(models), len(splits)), reason_codes["unknown"])
    lookup = {(row["display_name"], row["split"]): row for row in rows}
    for row_idx, model_name in enumerate(models):
        for col_idx, split in enumerate(splits):
            row = lookup.get((model_name, split))
            if row:
                matrix[row_idx, col_idx] = reason_codes.get(row.get("dominant_termination", "unknown"), reason_codes["unknown"])

    fig, ax = plt.subplots(figsize=(10, max(5, len(models) * 0.45)))
    im = ax.imshow(matrix, aspect="auto", cmap=ListedColormap(colors), vmin=-0.5, vmax=len(colors) - 0.5)
    cbar = fig.colorbar(im, ax=ax, ticks=list(reason_codes.values()))
    cbar.ax.set_yticklabels(list(reason_codes.keys()))
    ax.set_xticks(range(len(splits)))
    ax.set_xticklabels(splits, rotation=25, ha="right")
    ax.set_yticks(range(len(models)))
    ax.set_yticklabels(models)
    ax.set_title("Dominant Termination Reason")

    for i, model_name in enumerate(models):
        for j, split in enumerate(splits):
            row = lookup.get((model_name, split))
            if row:
                reason = row.get("dominant_termination", "unknown")
                rate = to_float(row.get("dominant_termination_rate")) * 100.0
                ax.text(j, i, f"{reason}\n{rate:.0f}%", ha="center", va="center", fontsize=7)

    fig.tight_layout()
    out_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_dir / "heatmap_dominant_termination.png", dpi=170)
    plt.close(fig)


def refresh_outputs(output_dir: Path, make_plots: bool) -> None:
    rows = collect_episode_csvs(output_dir)
    write_all_episodes(output_dir, rows)
    summary_csv = summarize_rows(output_dir, rows)
    if not make_plots:
        return

    heatmap_dir = output_dir / "heatmaps"
    plot_heatmap(summary_csv, heatmap_dir, "mean_reward", "Mean Reward", "reward", ".0f", "YlGn")
    plot_heatmap(summary_csv, heatmap_dir, "mean_ep_length", "Mean Episode Length", "steps", ".0f", "YlGn")
    plot_heatmap(summary_csv, heatmap_dir, "mean_max_length_progress_pct", "Mean Max-Length Progress", "%", ".1f", "YlGn")
    plot_heatmap(summary_csv, heatmap_dir, "mean_route_completion_pct", "Mean Route Completion", "%", ".1f", "YlGn")
    plot_heatmap(summary_csv, heatmap_dir, "success_rate_pct", "Success Rate", "%", ".1f", "YlGn")
    plot_termination_heatmap(summary_csv, heatmap_dir)


def evaluate_episode(model_spec: ModelSpec, model: Any, env: CarlaLaneFollowingEnv, config: dict[str, Any], split: str, episode: int) -> dict[str, Any]:
    started_at = datetime.now().isoformat(timespec="seconds")
    obs, info = env.reset()
    episode_start = time.time()
    route_id = info.get("route_id")
    total_reward = 0.0
    lateral_errors: list[float] = []
    heading_errors: list[float] = []
    steer_abs_values: list[float] = []
    steering_deltas: list[float] = []
    previous_steer = 0.0
    done = False

    while not done:
        action, _ = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, info = env.step(action)
        total_reward += float(reward)
        lateral_errors.append(abs(float(info.get("lateral_error", 0.0))))
        heading_errors.append(abs(float(info.get("heading_error", 0.0))))
        steer = float(info.get("steer", 0.0))
        steer_abs_values.append(abs(steer))
        steering_deltas.append(abs(steer - previous_steer))
        previous_steer = steer
        done = bool(terminated or truncated)

    episode_time_sec = time.time() - episode_start
    max_steps = config.get("termination", {}).get("max_steps", config.get("env", {}).get("max_episode_steps", 10000))
    episode_steps = int(info.get("episode_step", 0))
    step_completion = episode_steps / max(max_steps, 1)
    step_completion_pct = corrected_double_capped_pct(step_completion * 100.0)
    fps = episode_steps / episode_time_sec if episode_time_sec > 0 else 0.0
    termination_reason = info.get("termination_reason") or "unknown"

    return {
        "model_id": model_spec.model_id,
        "display_name": model_spec.display_name,
        "algorithm": model_spec.algorithm,
        "action_space": model_spec.action_mode,
        "checkpoint_label": model_spec.checkpoint_label,
        "model_path": model_spec.model_path,
        "split": split,
        "episode": episode,
        "total_reward": total_reward,
        "episode_length": episode_steps,
        "episode_steps": episode_steps,
        "max_steps": max_steps,
        "max_length_progress": f"{episode_steps}/{max_steps}",
        "step_completion": step_completion,
        "step_completion_pct": step_completion_pct,
        "max_length_progress_pct": step_completion_pct,
        "route_completion": float(info.get("route_completion", 0.0)),
        "success": bool(info.get("success", False)),
        "termination_reason": termination_reason,
        "collision": bool(info.get("collision", False)),
        "lane_departure": bool(info.get("lane_departure", False)),
        "wrong_heading": bool(info.get("wrong_heading", False)),
        "timeout": bool(info.get("timeout", False)),
        "stuck": bool(info.get("stuck", False)),
        "mean_lateral_error": mean(lateral_errors),
        "max_lateral_error": max(lateral_errors) if lateral_errors else 0.0,
        "mean_heading_error": mean(heading_errors),
        "mean_abs_steer": mean(steer_abs_values),
        "mean_abs_steer_delta": mean(steering_deltas),
        "steering_smoothness": mean(steering_deltas),
        "route_id": route_id,
        "observation_type": observation_label(config),
        "town": info.get("town"),
        "weather": info.get("weather"),
        "seed": config.get("training", {}).get("seed"),
        "episode_time_sec": round(episode_time_sec, 2),
        "fps": round(fps, 2),
        "fps_or_iter_speed": round(fps, 2),
        "started_at": started_at,
        "finished_at": datetime.now().isoformat(timespec="seconds"),
    }


def write_failure(output_dir: Path, model: ModelSpec, split: str, episode: int, exc: BaseException) -> None:
    row = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "model_id": model.model_id,
        "display_name": model.display_name,
        "split": split,
        "episode": episode,
        "error_type": type(exc).__name__,
        "error": str(exc),
        "traceback": traceback.format_exc(),
    }
    append_csv(
        output_dir / "failures.csv",
        row,
        ["time", "model_id", "display_name", "split", "episode", "error_type", "error", "traceback"],
    )


def selected_models(names: list[str] | None) -> list[ModelSpec]:
    if not names:
        return MODEL_SPECS
    wanted = set(names)
    models = [model for model in MODEL_SPECS if model.model_id in wanted or model.display_name in wanted]
    missing = wanted - {model.model_id for model in models} - {model.display_name for model in models}
    if missing:
        raise ValueError(f"Unknown model filter(s): {', '.join(sorted(missing))}")
    return models


def validate_paths(models: list[ModelSpec]) -> None:
    missing = []
    for model in models:
        for path in (model.model_path, model.config_path):
            if not Path(path).exists():
                missing.append(path)
    if missing:
        joined = "\n".join(f"  - {path}" for path in missing)
        raise FileNotFoundError(
            "Missing model/config path(s):\n"
            f"{joined}\n\n"
            "Run `python scripts/collect_required_models.py` to create the "
            "canonical required-model directory from local training artifacts."
        )


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate required CARLA RL models over all evaluation splits.")
    parser.add_argument("--episodes", type=int, default=None, help="Episodes per model/split. Defaults to each split config value.")
    parser.add_argument("--output-dir", default="results/evaluations/required_models_batch")
    parser.add_argument("--models", nargs="*", default=None, help="Optional model_id/display_name filters.")
    parser.add_argument("--splits", nargs="*", choices=SPLIT_ORDER, default=SPLIT_ORDER)
    parser.add_argument("--no-plots", action="store_true", help="Skip heatmap generation while evaluating.")
    parser.add_argument("--continue-on-error", action="store_true", help="Record a failure and continue to the next task.")
    parser.add_argument("--dry-run", action="store_true", help="Print planned tasks without starting CARLA environments.")
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    models = selected_models(args.models)
    validate_paths(models)

    plan = []
    for split in args.splits:
        for model in models:
            split_cfg = read_raw_yaml(SPLIT_CONFIGS[split])
            episodes = int(args.episodes if args.episodes is not None else split_cfg.get("evaluation", {}).get("episodes", 5))
            pair_csv = output_dir / "episodes" / f"{model.model_id}__{split}.csv"
            completed = completed_episode_indices(pair_csv)
            pending = [episode for episode in range(episodes) if episode not in completed]
            plan.append((model, split, episodes, pending, pair_csv))

    manifest = {
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "output_dir": str(output_dir),
        "splits": args.splits,
        "episodes_arg": args.episodes,
        "models": [model.__dict__ for model in models],
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Output directory: {output_dir}")
    for model, split, episodes, pending, _ in plan:
        print(f"{model.display_name:<24s} {split:<15s} total={episodes} pending={len(pending)}")
    if args.dry_run:
        refresh_outputs(output_dir, make_plots=not args.no_plots)
        return

    for model_spec, split, episodes, pending, pair_csv in plan:
        if not pending:
            continue
        print(f"\n=== {model_spec.display_name} | {split} ===", flush=True)
        env = None
        current_episode = pending[0] if pending else -1
        try:
            config = build_eval_config(model_spec, split)
            env = CarlaLaneFollowingEnv(config)
            model_cls = ALGO_MAP[model_spec.algorithm]
            model = model_cls.load(model_spec.model_path, env=env)

            for episode in pending:
                current_episode = episode
                print(f"Episode {episode + 1}/{episodes} ...", flush=True)
                row = evaluate_episode(model_spec, model, env, config, split, episode)
                append_csv(pair_csv, row, EPISODE_FIELDS)
                refresh_outputs(output_dir, make_plots=not args.no_plots)
                print(
                    f"  reward={row['total_reward']:.1f} "
                    f"len={row['episode_length']} "
                    f"completion={row['route_completion'] * 100:.1f}% "
                    f"success={row['success']} "
                    f"reason={row['termination_reason']}",
                    flush=True,
                )
        except Exception as exc:
            write_failure(output_dir, model_spec, split, current_episode, exc)
            refresh_outputs(output_dir, make_plots=not args.no_plots)
            print(f"FAILED: {model_spec.display_name} | {split} | episode={current_episode}: {exc}", flush=True)
            if not args.continue_on_error:
                raise
        finally:
            if env is not None:
                env.close()

    refresh_outputs(output_dir, make_plots=not args.no_plots)
    print(f"\nDone. Summary: {output_dir / 'summary_by_model_split.csv'}")
    if not args.no_plots:
        print(f"Heatmaps: {output_dir / 'heatmaps'}")


if __name__ == "__main__":
    main()
