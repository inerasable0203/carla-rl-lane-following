from __future__ import annotations

import argparse
import os
import shutil
from pathlib import Path

import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEST_ROOT = Path("results/completed/required_models")

SOURCE_DIRS = {
    "O1_PPO_rgb1_cont": Path("results/completed/continuous/O1_PPO_rgb1_cont"),
    "O2_PPO_rgb4_cont": Path("results/completed/continuous/O2_PPO_rgb4_cont"),
    "O3_PPO_rgb4_cont_fov70": Path("results/completed/continuous/O4_PPO_rgb4_cont_fov70"),
    "O4_PPO_rgb4_cont_fov110": Path("results/completed/continuous/O5_PPO_rgb4_cont_fov110"),
    "C0_PPO_rgb1_cont": Path("results/completed/continuous/O1_PPO_rgb1_cont"),
    "C1_DDPG_rgb4_cont": Path("results/checkpoints/continuous/20260615_090350"),
    "C2_TD3_rgb4_cont": Path("results/checkpoints/continuous/20260615_121916"),
    "C3_PPO_rgb4_cont": Path("results/completed/continuous/O2_PPO_rgb4_cont"),
    "D0_PPO_rgb1_disc11": Path("results/completed/discrete/D0_PPO_rgb1_disc11"),
    "D1_DQN_rgb4_disc11": Path("results/checkpoints/discrete/20260615_132655"),
    "D2_A2C_rgb4_disc11": Path("results/checkpoints/discrete/20260616_084025"),
    "D3_PPO_rgb4_disc11": Path("results/completed/discrete/D3_PPO_rgb4_disc11"),
}


def remove_existing(path: Path) -> None:
    if path.is_symlink() or path.is_file():
        path.unlink()
    elif path.exists():
        shutil.rmtree(path)


def link_or_copy_file(source: Path, target: Path, copy: bool) -> None:
    if copy:
        shutil.copy2(source, target)
        return

    relative_source = os.path.relpath(source.resolve(), start=target.parent.resolve())
    target.symlink_to(relative_source)


def write_normalized_config(source_config: Path, target_config: Path, model_id: str) -> None:
    with source_config.open("r", encoding="utf-8") as file:
        config = yaml.safe_load(file) or {}
    config["experiment_id"] = model_id
    with target_config.open("w", encoding="utf-8") as file:
        yaml.safe_dump(config, file, allow_unicode=True, sort_keys=False)


def collect_model(model_id: str, source: Path, dest_root: Path, copy: bool, overwrite: bool) -> str:
    source_abs = (PROJECT_ROOT / source).resolve()
    target = PROJECT_ROOT / dest_root / model_id

    if not source_abs.exists():
        raise FileNotFoundError(f"{model_id}: source does not exist: {source}")
    if not (source_abs / "final.zip").exists():
        raise FileNotFoundError(f"{model_id}: missing final.zip under {source}")
    if not (source_abs / "config.yaml").exists():
        raise FileNotFoundError(f"{model_id}: missing config.yaml under {source}")

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        if not overwrite:
            return "skipped"
        remove_existing(target)

    target.mkdir(parents=True, exist_ok=True)
    write_normalized_config(source_abs / "config.yaml", target / "config.yaml", model_id)

    for artifact in sorted(source_abs.glob("*.zip")):
        link_or_copy_file(artifact, target / artifact.name, copy=copy)

    state_file = source_abs / "training_state.json"
    if state_file.exists():
        link_or_copy_file(state_file, target / state_file.name, copy=copy)

    if copy:
        return "copied"
    return "linked"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Collect the 12 required model artifacts under their canonical experiment names."
    )
    parser.add_argument("--dest-root", default=str(DEST_ROOT))
    parser.add_argument("--copy", action="store_true", help="Copy directories instead of creating symlinks.")
    parser.add_argument("--overwrite", action="store_true", help="Replace existing collected model entries.")
    args = parser.parse_args()

    dest_root = Path(args.dest_root)
    outcomes = {"linked": 0, "copied": 0, "skipped": 0}
    for model_id, source in SOURCE_DIRS.items():
        status = collect_model(
            model_id=model_id,
            source=source,
            dest_root=dest_root,
            copy=args.copy,
            overwrite=args.overwrite,
        )
        outcomes[status] += 1
        print(f"{status:7s} {model_id} <- {source}")

    print(
        "Done: "
        f"linked={outcomes['linked']} "
        f"copied={outcomes['copied']} "
        f"skipped={outcomes['skipped']} "
        f"dest={dest_root}"
    )


if __name__ == "__main__":
    main()
