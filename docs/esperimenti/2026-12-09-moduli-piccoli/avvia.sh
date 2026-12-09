#!/bin/sh
# Aspetta la fine della prova 34 (processo principale 688930), poi lancia la 35 a 2 processi.
cd "$(dirname "$0")"
while kill -0 688930 2>/dev/null; do sleep 60; done
sleep 30
exec /home/daniele/dev/AutCell.NET/.venv/bin/python moduli.py moduli 2 >> moduli.log 2>&1
