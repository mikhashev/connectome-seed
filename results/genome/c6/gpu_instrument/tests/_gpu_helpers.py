"""Torch/CUDA probe and subprocess helpers for gpu_instrument/tests.

Kept in a uniquely named module (not conftest.py) so pytest can collect
gpu_instrument/tests alongside gpu_instrument/tests_ext without conftest
module-name collisions.
"""
import os

for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import pathlib  # noqa: E402
import subprocess  # noqa: E402
import sys  # noqa: E402

import pytest  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
GI = HERE.parent
if str(GI) not in sys.path:
    sys.path.insert(0, str(GI))

import instrument as I  # noqa: E402


def torch_available():
    if not I.TORCH_PY.is_file():
        return False
    r = subprocess.run([str(I.TORCH_PY), "-c", "import torch; print(torch.cuda.is_available())"],
                       capture_output=True, text=True)
    return r.returncode == 0 and r.stdout.strip() == "True"


needs_gpu = pytest.mark.skipif(not torch_available(), reason="torch venv or CUDA absent")


def run_torch(code, env=None, cwd=GI):
    e = dict(os.environ)
    for v in ("CUBLAS_WORKSPACE_CONFIG", "GPU_INSTRUMENT_FLAGS_OFF", "GPU_INSTRUMENT_DEVICE"):
        e.pop(v, None)
    e.update(env or {})
    return subprocess.run([str(I.TORCH_PY), "-c", code], capture_output=True, text=True,
                          cwd=cwd, env=e)
