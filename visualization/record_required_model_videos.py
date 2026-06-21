"""Record one rollout video for each required model.

By default this records the checkpoint nearest to 200k training steps, using
the same evaluation config builder as eval/evaluate_all_models.py. Existing
final videos in the output directory are skipped on later runs.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import cv2
import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from eval.evaluate_all_models import (  # noqa: E402
    MODEL_SPECS,
    SPLIT_CONFIGS,
    ModelSpec,
    build_eval_config,
)

CHECKPOINT_RE = re.compile(r"checkpoint_(\d+)_steps\.zip$")


@dataclass(frozen=True)
class RecordingPlan:
    model: ModelSpec
    model_path: Path
    config_path: Path
    checkpoint_step: int | None
    split: str
    eval_max_steps: int


def safe_file_stem(name: str) -> str:
    return "_".join(name.strip().split())


def video_duration_seconds(path: Path) -> float:
    cap = cv2.VideoCapture(str(path))
    try:
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
        frames = float(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0.0)
    finally:
        cap.release()
    if fps <= 0.0:
        return 0.0
    return frames / fps


def add_title_metadata_or_move(source: Path, target: Path, title: str) -> None:
    if source == target:
        return

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        source.replace(target)
        return

    command = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(source),
        "-metadata",
        f"title={title}",
        "-codec",
        "copy",
        str(target),
    ]
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)
    source.unlink(missing_ok=True)


def checkpoint_search_dirs(model: ModelSpec) -> list[Path]:
    model_dir = (PROJECT_ROOT / model.model_path).parent
    dirs = [model_dir]
    for sibling in sorted(model_dir.parent.glob(f"{model_dir.name}*")):
        if sibling.is_dir() and sibling not in dirs:
            dirs.append(sibling)
    return dirs


def checkpoint_step(path: Path) -> int | None:
    match = CHECKPOINT_RE.fullmatch(path.name)
    if match is None:
        return None
    return int(match.group(1))


def select_checkpoint(model: ModelSpec, target_step: int, use_final: bool) -> tuple[Path, int | None]:
    final_path = PROJECT_ROOT / model.model_path
    if use_final:
        if not final_path.exists():
            raise FileNotFoundError(f"Missing final model: {model.model_path}")
        return final_path, None

    candidates: list[tuple[int, Path]] = []
    for directory in checkpoint_search_dirs(model):
        for path in directory.glob("checkpoint_*_steps.zip"):
            step = checkpoint_step(path)
            if step is not None:
                candidates.append((step, path))

    if not candidates:
        raise FileNotFoundError(
            f"No checkpoint_*_steps.zip found near {model.model_path}; "
            "use --use-final to record final.zip instead."
        )

    selected_step, selected_path = min(
        candidates,
        key=lambda item: (abs(item[0] - target_step), item[0] > target_step, item[0]),
    )
    return selected_path, selected_step


def eval_max_steps(config: dict[str, Any]) -> int:
    return int(
        config.get("termination", {}).get(
            "max_steps",
            config.get("env", {}).get("max_episode_steps", 5000),
        )
    )


def write_eval_config(model: ModelSpec, split: str, output_dir: Path) -> tuple[Path, dict[str, Any]]:
    config = build_eval_config(model, split)
    config_dir = output_dir / "_eval_configs"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / f"{safe_file_stem(model.model_id)}__{split}.yaml"
    with config_path.open("w", encoding="utf-8") as file:
        yaml.safe_dump(config, file, sort_keys=False)
    return config_path, config


def apply_recording_overrides(
    config: dict[str, Any],
    weather: str | None,
) -> None:
    if weather:
        config.setdefault("carla", {})["weather"] = weather
        config.setdefault("weather", {})["train_pool"] = []


def build_recording_plan(
    model: ModelSpec,
    output_dir: Path,
    split: str,
    target_step: int,
    use_final: bool,
    weather: str | None,
) -> RecordingPlan:
    model_path, selected_step = select_checkpoint(model, target_step, use_final)
    config_path, config = write_eval_config(model, split, output_dir)
    apply_recording_overrides(config, weather=weather)
    with config_path.open("w", encoding="utf-8") as file:
        yaml.safe_dump(config, file, sort_keys=False)
    return RecordingPlan(
        model=model,
        model_path=model_path,
        config_path=config_path,
        checkpoint_step=selected_step,
        split=split,
        eval_max_steps=eval_max_steps(config),
    )


def run_record_late(
    plan: RecordingPlan,
    output_path: Path,
    fps: int,
    steps: int,
    width: int,
    height: int,
) -> None:
    command = [
        sys.executable,
        "visualization/record_late.py",
        "--model",
        str(plan.model_path),
        "--config",
        str(plan.config_path),
        "--algorithm",
        plan.model.algorithm,
        "--steps",
        str(steps),
        "--episodes",
        "1",
        "--fps",
        str(fps),
        "--width",
        str(width),
        "--height",
        str(height),
        "--out",
        str(output_path),
        "--stop-on-done",
    ]
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def validate_base_paths(models: list[ModelSpec]) -> None:
    missing: list[str] = []
    for model in models:
        path = PROJECT_ROOT / model.config_path
        if not path.exists():
            missing.append(f"{model.model_id} config: {model.config_path}")
    if missing:
        joined = "\n".join(f"  - {item}" for item in missing)
        raise FileNotFoundError(f"Missing required config path(s):\n{joined}")


def select_models(filters: list[str] | None) -> list[ModelSpec]:
    if not filters:
        return list(MODEL_SPECS)

    wanted = set(filters)
    selected = [
        model
        for model in MODEL_SPECS
        if model.model_id in wanted or model.display_name in wanted
    ]
    found = {model.model_id for model in selected} | {model.display_name for model in selected}
    missing = sorted(wanted - found)
    if missing:
        raise ValueError(f"Unknown model filter(s): {', '.join(missing)}")
    return selected


def record_model(
    plan: RecordingPlan,
    output_dir: Path,
    min_seconds: float,
    max_attempts: int,
    fps: int,
    steps: int,
    width: int,
    height: int,
    keep_attempts: bool,
    rerun_existing: bool,
) -> str:
    title = plan.model.display_name
    safe_name = safe_file_stem(plan.model.model_id)
    final_path = output_dir / f"{safe_name}.mp4"

    checkpoint_label = (
        f"{plan.checkpoint_step} steps" if plan.checkpoint_step is not None else "final"
    )
    print(
        f"\n=== {title} ({plan.model.model_id}) | {checkpoint_label} | {plan.split} ===",
        flush=True,
    )
    print(f"Model: {plan.model_path}", flush=True)
    print(f"Eval config: {plan.config_path}", flush=True)

    if final_path.exists() and not rerun_existing:
        duration = video_duration_seconds(final_path)
        status = "meets requirement" if duration >= min_seconds else "best effort"
        print(f"Skip existing video: {final_path} ({duration:.2f}s, {status})", flush=True)
        return "skipped"

    best_path: Path | None = final_path if final_path.exists() else None
    best_duration = video_duration_seconds(final_path) if final_path.exists() else -1.0
    if best_path is not None:
        print(f"Existing video is current best: {best_duration:.2f}s", flush=True)

    for attempt in range(1, max_attempts + 1):
        attempt_path = output_dir / f".{safe_name}__attempt_{attempt}.mp4"
        attempt_path.unlink(missing_ok=True)

        print(f"Attempt {attempt}/{max_attempts}: recording one episode...", flush=True)
        try:
            run_record_late(
                plan,
                attempt_path,
                fps=fps,
                steps=steps,
                width=width,
                height=height,
            )
        except subprocess.CalledProcessError as exc:
            duration = video_duration_seconds(attempt_path) if attempt_path.exists() else 0.0
            if duration <= 0.0:
                print(f"Attempt failed with exit code {exc.returncode}", flush=True)
                continue
            print(
                f"Attempt exited with code {exc.returncode}, "
                f"but produced a readable {duration:.2f}s video.",
                flush=True,
            )
        else:
            duration = video_duration_seconds(attempt_path)

        print(f"Duration: {duration:.2f}s", flush=True)
        if duration >= min_seconds:
            final_path.unlink(missing_ok=True)
            add_title_metadata_or_move(attempt_path, final_path, title=title)
            if not keep_attempts:
                for stale in output_dir.glob(f".{safe_name}__attempt_*.mp4"):
                    stale.unlink(missing_ok=True)
            print(f"Saved: {final_path}", flush=True)
            return "recorded"

        if duration > best_duration:
            if best_path is not None and best_path != final_path and not keep_attempts:
                best_path.unlink(missing_ok=True)
            best_path = attempt_path
            best_duration = duration
            print(f"New best short attempt: {best_duration:.2f}s", flush=True)
        elif not keep_attempts:
            attempt_path.unlink(missing_ok=True)

        print(f"Shorter than {min_seconds:.0f}s; retrying.", flush=True)

    if best_path is not None and best_duration > 0.0:
        if best_path != final_path:
            final_path.unlink(missing_ok=True)
            add_title_metadata_or_move(best_path, final_path, title=title)
        if not keep_attempts:
            for stale in output_dir.glob(f".{safe_name}__attempt_*.mp4"):
                stale.unlink(missing_ok=True)
        print(
            f"Saved best-effort video: {final_path} "
            f"({best_duration:.2f}s, below {min_seconds:.0f}s)",
            flush=True,
        )
        return "best_effort"

    print(f"FAILED: {title} could not produce a usable video.", flush=True)
    return "failed"


def default_output_dir(split: str, checkpoint_step: int, use_final: bool) -> str:
    if use_final:
        suffix = "final"
    else:
        suffix = f"ckpt{checkpoint_step // 1000}k"
    return f"results/videos/required_models_{suffix}_{split}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Record one sufficiently long episode video for each required CARLA RL model."
    )
    parser.add_argument(
        "--output-dir",
        default=None,
        help="Directory for videos. Existing final videos are skipped by default.",
    )
    parser.add_argument(
        "--split",
        choices=sorted(SPLIT_CONFIGS),
        default="seen",
        help="Evaluation split used to build the recording environment config.",
    )
    parser.add_argument("--checkpoint-step", type=int, default=200000)
    parser.add_argument(
        "--use-final",
        action="store_true",
        help="Record final.zip instead of the checkpoint nearest --checkpoint-step.",
    )
    parser.add_argument("--min-seconds", type=float, default=60.0)
    parser.add_argument("--max-attempts", type=int, default=10)
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument(
        "--weather",
        default=None,
        help="Optional fixed CARLA weather override for the recording config.",
    )
    parser.add_argument(
        "--steps",
        type=int,
        default=1320,
        help=(
            "Maximum rollout steps for recording. Use 0 to use the eval config "
            "termination/env max steps."
        ),
    )
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument(
        "--models",
        nargs="*",
        default=None,
        help="Optional model_id/display_name filters. Defaults to all 12 required models.",
    )
    parser.add_argument("--keep-attempts", action="store_true")
    parser.add_argument(
        "--rerun-existing",
        action="store_true",
        help="Record again even when the final model video already exists.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print selected checkpoints/configs without recording.",
    )
    args = parser.parse_args()

    output_dir = Path(
        args.output_dir
        or default_output_dir(args.split, args.checkpoint_step, args.use_final)
    )
    output_dir = output_dir if output_dir.is_absolute() else PROJECT_ROOT / output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    models = select_models(args.models)
    validate_base_paths(models)

    plans = [
        build_recording_plan(
            model,
            output_dir=output_dir,
            split=args.split,
            target_step=args.checkpoint_step,
            use_final=args.use_final,
            weather=args.weather,
        )
        for model in models
    ]

    print(f"Output dir: {output_dir}", flush=True)
    print(f"Models: {len(plans)}", flush=True)
    print(f"Split: {args.split}", flush=True)
    print(
        "Checkpoint mode: "
        + ("final.zip" if args.use_final else f"nearest to {args.checkpoint_step} steps"),
        flush=True,
    )
    if args.weather:
        print(f"Weather override: {args.weather}", flush=True)
    print(
        f"Requirement: one episode per model, duration >= {args.min_seconds:.0f}s, "
        f"up to {args.max_attempts} attempts",
        flush=True,
    )

    for plan in plans:
        selected = (
            f"{plan.checkpoint_step} steps" if plan.checkpoint_step is not None else "final"
        )
        effective_steps = plan.eval_max_steps if args.steps == 0 else args.steps
        print(
            f"Plan: {plan.model.display_name:<24s} "
            f"model={plan.model_path} "
            f"checkpoint={selected} "
            f"record_steps={effective_steps} "
            f"eval_max_steps={plan.eval_max_steps}",
            flush=True,
        )

    if args.dry_run:
        print("Dry run complete. No videos recorded.", flush=True)
        return

    outcomes = {"recorded": 0, "best_effort": 0, "skipped": 0, "failed": 0}
    failures: list[str] = []
    for plan in plans:
        effective_steps = plan.eval_max_steps if args.steps == 0 else args.steps
        outcome = record_model(
            plan,
            output_dir=output_dir,
            min_seconds=args.min_seconds,
            max_attempts=args.max_attempts,
            fps=args.fps,
            steps=effective_steps,
            width=args.width,
            height=args.height,
            keep_attempts=args.keep_attempts,
            rerun_existing=args.rerun_existing,
        )
        outcomes[outcome] += 1
        if outcome == "failed":
            failures.append(plan.model.model_id)

    print("\nDone.", flush=True)
    print(f"Videos saved under: {output_dir}", flush=True)
    print(
        "Summary: "
        f"recorded={outcomes['recorded']} "
        f"best_effort={outcomes['best_effort']} "
        f"skipped={outcomes['skipped']} "
        f"failed={outcomes['failed']}",
        flush=True,
    )
    if failures:
        print(f"Failed models: {', '.join(failures)}", flush=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
