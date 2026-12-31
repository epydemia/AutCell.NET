#!/bin/bash
# Prova 64: per ogni base registra gli stati, poi decodificatore e lettura delta; alla fine la batteria.
# La base 1 è la baseline 7: gli stati sono quelli della prova 62 (identici bit per bit, controllato).
cd "$(dirname "$0")"
PY=~/dev/AutCell.NET/.venv/bin/python; ST=~/dev/AutCell-k64-stati
export PYTHONPATH=~/dev/AutCell-k64 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 GA10_LATO=16
mkdir -p rall
$PY rall.py analizza 1 ~/dev/AutCell-k62-stati rall > analizza_b1.log 2>&1 || echo "ANALISI 1 FALLITA"
for B in 1.1 1.3 1.6 2; do
  $PY rall.py registra $B $ST/b$B > registra_b$B.log 2>&1 || { echo "REGISTRAZIONE $B FALLITA"; continue; }
  $PY rall.py analizza $B $ST/b$B rall > analizza_b$B.log 2>&1 || echo "ANALISI $B FALLITA"
  echo "base $B fatta $(date +%H:%M)"
done
$PY rall.py batteria rall > batteria.log 2>&1 || echo "BATTERIA FALLITA"
echo FINE
