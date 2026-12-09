#!/bin/sh
# Prova 34: passa da 3 a 2 processi (memoria del Pi: 3,7 GB senza swap) dopo i primi 3 run di memoria.
L=isolamento.log
until [ "$(grep -c '^\[' $L)" -ge 3 ]; do sleep 20; done
P=$(ps -eo pid,args | awk '$2 ~ /python$/ && $3=="isolamento.py" {print $1}')
desc() { for c in $(ps -o pid= --ppid "$1"); do echo $c; desc $c; done; }
K="$P $(desc $P)"
echo "[$(date +%H:%M:%S)] riavvio a 2 processi per la memoria; fermo $K" >> $L
kill $K; sleep 5; kill -9 $K 2>/dev/null
exec ~/dev/AutCell.NET/.venv/bin/python isolamento.py isolamento 2 >> $L 2>&1
