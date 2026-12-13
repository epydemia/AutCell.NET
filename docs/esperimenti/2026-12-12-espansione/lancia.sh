#!/bin/sh
# Prova 53, seconda parte: XOR con f più alto, poi primo e secondo sulle configurazioni migliori.
export PYTHONPATH=$HOME/dev/AutCell-m6 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
PY=$HOME/dev/AutCell.NET/.venv/bin/python
ESP_REGOLE='XOR' ESP_CONF='N 1000 f 0.30 K 32|N 1000 f 0.40 K 32|N 4000 f 0.30 K 32' $PY espansione.py ../2026-12-11-direzioni-deboli/stati esp 3
ESP_REGOLE='primo|secondo' ESP_CONF='N 1000 f 0.20 K 32|N 4000 f 0.20 K 32|N 16000 f 0.20 K 32|N 4000 f 0.10 K 128' $PY espansione.py ../2026-12-11-direzioni-deboli/stati esp 3
