#!/bin/bash
# Prova 64, dopo catena2.sh: batteria del controllo (base 1,3, rall_seed = seme + 100), in rall/controllo.
cd "$(dirname "$0")"
PY=~/dev/AutCell.NET/.venv/bin/python
export PYTHONPATH=~/dev/AutCell-k64 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 GA10_LATO=16
while ! grep -qE "FINE2|FALLITA" catena2.log; do sleep 60; done
$PY rall.py batteria rall/controllo 1.3 0,1,2 3 100 > batteria_controllo.log 2>&1 || echo "BATTERIA CONTROLLO FALLITA"
echo FINE3
