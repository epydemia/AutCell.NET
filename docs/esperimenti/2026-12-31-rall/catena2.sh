#!/bin/bash
# Prova 64, dopo catena.sh: decodificatore con poche prove su tutte le basi, poi il controllo del seme
# dei rami (base 1,3 con rall_seed = seme + 100) con le stesse misure, in rall/controllo.
cd "$(dirname "$0")"
PY=~/dev/AutCell.NET/.venv/bin/python; ST=~/dev/AutCell-k64-stati
export PYTHONPATH=~/dev/AutCell-k64 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1 GA10_LATO=16
while ! grep -q FINE catena.log; do sleep 60; done
$PY rall.py poche rall 1:~/dev/AutCell-k62-stati 1.1:$ST/b1.1 1.3:$ST/b1.3 1.6:$ST/b1.6 2:$ST/b2 > poche.log 2>&1 || echo "POCHE FALLITE"
mkdir -p rall/controllo
$PY rall.py registra 1.3 $ST/b1.3-r100 0,1,2 1500 100 > registra_controllo.log 2>&1 || { echo "REGISTRAZIONE CONTROLLO FALLITA"; exit 1; }
$PY rall.py analizza 1.3 $ST/b1.3-r100 rall/controllo > analizza_controllo.log 2>&1 || echo "ANALISI CONTROLLO FALLITA"
$PY rall.py poche rall/controllo 1.3:$ST/b1.3-r100 > poche_controllo.log 2>&1 || echo "POCHE CONTROLLO FALLITE"
echo FINE2
