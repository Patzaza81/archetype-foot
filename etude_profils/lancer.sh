#!/bin/sh
# Filtre quotidien de l'étude des profils : python -I, depuis la racine du dépôt. Usage : sh etude_profils/lancer.sh [AAAA-MM-JJ] [jours]
set -e
JOUR=${1:-$(TZ=Africa/Douala date +%F)}
python3 -I etude_profils/donnees.py "$JOUR"
python3 -I etude_profils/filtre.py "$JOUR" "${2:-3}"
