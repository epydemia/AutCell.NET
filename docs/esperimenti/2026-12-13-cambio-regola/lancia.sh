#!/bin/sh
# Prova 56 sul Pi: prima il cambio di regola (36 apprendimenti), poi la dimensione dell'espansione (12).
ST=${1:-$HOME/dev/AutCell-m6/docs/esperimenti/2026-12-11-direzioni-deboli/stati}
cd "$(dirname "$0")"
PY=${PY:-$HOME/dev/AutCell.NET/.venv/bin/python}
"$PY" cambio.py "$ST" cambio 3
"$PY" dimensione.py "$ST" dimensione 3
