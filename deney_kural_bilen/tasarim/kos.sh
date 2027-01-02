#!/bin/bash
cd "$(dirname "$0")"; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python3 "$@" 2> >(grep -v frames_dense >&2)
