#!/bin/bash
# Prova 62: dopo la registrazione, decodifica offline e poi apprendimento.
cd "$(dirname "$0")"
PY=~/dev/AutCell.NET/.venv/bin/python; ST=~/dev/AutCell-k62-stati
export PYTHONPATH=~/dev/AutCell-k62 OMP_NUM_THREADS=1 NUMBA_NUM_THREADS=1
while ps -eo args | grep -q "^[^ ]*python registra3.py"; do sleep 30; done
ls $ST/meta_s{0,1,2}.json || { echo "REGISTRAZIONE FALLITA"; exit 1; }
$PY decodifica.py $ST difficolta > decodifica.log 2>&1 || echo "DECODIFICA FALLITA"
$PY difficolta.py $ST difficolta 3 > difficolta.log 2>&1 || echo "APPRENDIMENTO FALLITO"
$PY controllo_decodifica.py $ST > controllo.log 2>&1 || echo "CONTROLLO FALLITO"
echo FINE
