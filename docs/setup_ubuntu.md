# Ubuntu setup for CARLA 0.9.14

This project targets CARLA 0.9.14 with Python 3.8. A plain `git clone` is not
enough because the simulator and Python packages must be installed on the target
machine.

## 1. Install CARLA 0.9.14 simulator

Download and unpack the CARLA 0.9.14 Linux package on the Ubuntu machine that
will run the server. Keep the simulator version matched with the Python package:

```text
CARLA simulator: 0.9.14
Python package: carla==0.9.14
```

Do not mix a 0.9.14 Python client with a different CARLA server version unless
you are intentionally testing compatibility.

This project uses `Town11` for training and `Town12` for unseen-town
evaluation. If those maps are missing, install the CARLA 0.9.14 AdditionalMaps
package.

## 2. Create the Python environment

From this repository:

```bash
python3.8 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If `python3.8` is not available, install Python 3.8 through your Ubuntu package
source, `pyenv`, Conda, or another environment manager. The important part is
that `python --version` inside the environment reports Python 3.8.x.

## 3. Verify the CARLA Python package

```bash
python -c "import carla; print(carla.__version__)"
```

Expected output:

```text
0.9.14
```

## 4. Start the CARLA server

From the CARLA 0.9.14 install directory:

```bash
./CarlaUE4.sh -carla-rpc-port=2000
```

Leave that terminal running. In a second terminal, activate the project
environment and test the client connection:

```bash
source .venv/bin/activate
python scripts/check_carla_connection.py --config configs/env_town11_train.yaml --check-maps
```

## 5. Run the first rollout

```bash
python scripts/random_rollout.py --config configs/env_town11_train.yaml --steps 100
```

Optional video output:

```bash
python scripts/random_rollout.py --config configs/env_town11_train.yaml --steps 200 --save-video results/videos/random_rollout.mp4
```

If this works, the repository is ready for PPO training scripts.
