"""Accessibilité de base (ISO 25010 – Facilité d'utilisation) : audit axe-core dans un vrai navigateur.

Critère : aucune violation de gravité « serious » ou « critical » (règles WCAG 2.x A/AA d'axe-core).
Le rapport complet de chaque page est enregistré dans reports/accessibilite/.
"""

import json
from pathlib import Path

import pytest

pytest.importorskip("axe_playwright_python")
from axe_playwright_python.sync_playwright import Axe  # noqa: E402

from tests.e2e.conftest import ADHERENT, ADMIN, BASE_URL, BIBLIO, se_connecter  # noqa: E402

pytestmark = [
    pytest.mark.e2e,
    pytest.mark.skipif(not BASE_URL, reason="E2E_BASE_URL non défini (application non lancée)"),
]
SORTIE = Path(__file__).resolve().parents[2] / "reports" / "accessibilite"

PAGES = [
    (None, "/", "accueil"),
    (None, "/connexion", "connexion"),
    (BIBLIO, "/tableau-de-bord", "tableau_de_bord"),
    (BIBLIO, "/catalogue", "catalogue"),
    (BIBLIO, "/livres/1", "fiche_livre"),
    (BIBLIO, "/livres/nouveau", "formulaire_livre"),
    (BIBLIO, "/prets", "prets"),
    (ADHERENT, "/reservations", "reservations"),
    (ADMIN, "/admin/utilisateurs", "utilisateurs"),
    (ADMIN, "/admin/audit", "audit"),
]


@pytest.mark.parametrize("compte, chemin, nom", PAGES, ids=[p[2] for p in PAGES])
def test_axe_aucune_violation_grave(page, compte, chemin, nom):
    if compte:
        se_connecter(page, *compte)
    page.goto(f"{BASE_URL}{chemin}")
    page.wait_for_timeout(900)  # fin des animations d'apparition
    resultats = Axe().run(page)
    violations = resultats.response["violations"]
    SORTIE.mkdir(parents=True, exist_ok=True)
    rapport = json.dumps(violations, indent=2, ensure_ascii=False)
    (SORTIE / f"{nom}.json").write_text(rapport, encoding="utf-8")
    graves = [v for v in violations if v["impact"] in ("serious", "critical")]
    detail = [(v["id"], v["impact"], len(v["nodes"])) for v in graves]
    assert not graves, f"Violations graves sur {chemin} : {detail}"
