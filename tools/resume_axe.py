"""Résumé des rapports axe-core (reports/accessibilite/*.json).

Nombre de violations par page et par gravité.
"""

import json
from collections import Counter
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent.parent / "reports" / "accessibilite"

total = Counter()
print(f"{'Page':<20}{'critical':>10}{'serious':>10}{'moderate':>10}{'minor':>8}   règles")
for fichier in sorted(DOSSIER.glob("*.json")):
    violations = json.loads(fichier.read_text(encoding="utf-8"))
    c = Counter(v["impact"] for v in violations)
    total.update(c)
    regles = ", ".join(v["id"] for v in violations) or "—"
    comptes = f"{c['critical']:>10}{c['serious']:>10}{c['moderate']:>10}{c['minor']:>8}"
    print(f"{fichier.stem:<20}{comptes}   {regles}")
print("-" * 70)
print(f"{'TOTAL':<20}{total['critical']:>10}{total['serious']:>10}{total['moderate']:>10}{total['minor']:>8}")
