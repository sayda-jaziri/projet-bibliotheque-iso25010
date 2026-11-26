#!/bin/sh
# SCA : pip-audit exécuté dans un conteneur Linux (contourne le problème de certificat SSL du poste Windows).
# Usage : docker run --rm -v "<projet>:/src:ro" python:3.12-slim sh /src/tools/pip_audit_docker.sh [fichier]
#   fichier par défaut : /src/requirements.txt
#   pour les versions EXACTES de l'image : /src/reports/securite/requirements-image.txt (pip freeze de l'image)
set -e
FICHIER="${1:-/src/requirements.txt}"
pip install -q --root-user-action=ignore --disable-pip-version-check pip-audit
echo "== pip-audit $(pip-audit --version | cut -d' ' -f2) – base de vulnérabilités : PyPI Advisory (OSV) =="
echo "== Dépendances analysées : $FICHIER ($(grep -c . "$FICHIER") lignes) =="
cat "$FICHIER"
echo
pip-audit --requirement "$FICHIER" --desc on --progress-spinner off
