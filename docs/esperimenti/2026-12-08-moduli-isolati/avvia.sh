#!/bin/sh
# aspetta la fine dell'esperimento 33, poi lancia il 34
while ps -eo pid,args | awk '$2 ~ /python$/ && $3=="conferma.py"' | grep -q .; do sleep 60; done
cd "$(dirname "$0")"
exec ~/dev/AutCell.NET/.venv/bin/python isolamento.py isolamento 3 > isolamento.log 2>&1
