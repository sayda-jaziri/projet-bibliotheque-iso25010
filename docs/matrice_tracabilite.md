# Matrice de traçabilité – exigence ↔ test ↔ outil ↔ résultat

> **Règle d'or** : la colonne « Résultat » ne se remplit qu'avec un résultat **réellement exécuté**,
> avec le fichier de preuve correspondant dans `reports/`. Jamais de résultat inventé.

## 1. Règles métier (aptitude fonctionnelle)

| ID | Exigence | Tests | Outil | Résultat | Preuve |
|---|---|---|---|---|---|
| RM1 | Un adhérent a au plus 3 prêts en cours (EN_COURS ou EN_RETARD) | `unit/test_regles.py::test_RM1_*`, `integration/test_prets.py::test_RM1_quatrieme_pret_refuse` | pytest | | `reports/pytest.html` |
| RM2 | Durée de prêt 14 jours ; au-delà, passage EN_RETARD | `test_RM2_*` (unit), `test_RM2_RM3_RM4_retard_penalite_puis_blocage` | pytest | | |
| RM3 | Pénalité 0,5 DT/jour de retard, plafond 20 DT | `test_RM3_*` (unit), `test_RM2_RM3_RM4_…` | pytest | | |
| RM4 | Pas d'emprunt avec une pénalité impayée | `test_RM4_*` (unit), `test_RM2_RM3_RM4_…` | pytest | | |
| RM5 | Un exemplaire n'est prêté qu'à une personne à la fois | `test_RM5_*`, `reliability/test_emprunts_repetes_…` | pytest | | |
| RM6 | ISBN-13 valide et unique ; email et code exemplaire uniques | `test_RM6_*`, `test_admin_cree_utilisateur_et_email_unique` | pytest | | |
| RM7 | Réservation seulement si aucun exemplaire disponible ; une seule en attente par livre | `test_RM7_*`, `test_reservation_satisfaite_a_l_emprunt` | pytest | | |
| WF1 | Transitions du prêt : EN_COURS→{EN_RETARD,RENDU}, EN_RETARD→RENDU, RENDU→CLOTURE ; les autres sont refusées (409) | `test_WF1_*` | pytest | | |
| WF2 | Clôture impossible si pénalité non payée | `test_RM2_RM3_RM4_…` | pytest | | |

## 2. Exigences fonctionnelles du cahier des charges (§4)

| ID | Exigence | Tests | Outil | Résultat | Preuve |
|---|---|---|---|---|---|
| EF1 | Authentification + 3 rôles aux droits différenciés | `integration/test_auth_roles.py` | pytest | | |
| EF2 | CRUD complet sur ≥ 4 entités liées | `integration/test_catalogue.py` (livre, auteur, exemplaire), `test_auth_roles.py` (utilisateur) | pytest | | |
| EF3 | Workflow à statuts | WF1, WF2 | pytest | | |
| EF4 | Tableau de bord avec filtres | `test_dashboard_indicateurs`, `e2e::test_bibliothecaire_voit_tableau_de_bord` | pytest, Playwright | | |
| EF5 | Recherche paginée sur entité à fort volume | `test_recherche_pagination_et_filtres` + Locust | pytest, Locust | | |
| EF6 | Journal d'audit | `test_changement_de_role_journalise`, `test_audit_creation_livre` | pytest | | |

## 3. Exigences qualité ISO 25010 (§6)

| ID | Caractéristique | Exigence mesurable | Test / outil | Résultat | Preuve |
|---|---|---|---|---|---|
| Q-FON | Aptitude fonctionnelle | 100 % des tests fonctionnels passent | pytest + Playwright | | `reports/pytest.html` |
| Q-PERF | Efficacité de performance | p95 < 500 ms, 20 utilisateurs, 10 000 livres, 0 % d'erreurs | Locust | | `reports/locust.html` |
| Q-COMP | Compatibilité | Parcours E2E OK sur Chromium et Firefox | Playwright | | `reports/e2e.html` |
| Q-UTIL | Facilité d'utilisation | Score SUS ≥ 70 ; Lighthouse accessibilité ≥ 90 | Questionnaire, Lighthouse | | captures |
| Q-FIA | Fiabilité | Rollback complet en cas de panne ; jamais de 500 sur entrée invalide ; données conservées après redémarrage BDD | `tests/reliability`, `docker compose restart db` | | |
| Q-SEC | Sécurité | 0 alerte High (Bandit, ZAP) ; 0 CVE non justifiée (pip-audit) ; 403 sur accès non autorisé ; D01–D07 conformes | Bandit, pip-audit, ZAP, pytest | | `reports/bandit.html`, `reports/zap_*.html` |
| Q-MAIN | Maintenabilité | Couverture ≥ 80 % ; complexité cyclomatique ≤ 10 par fonction ; ruff 0 erreur | pytest-cov, radon, ruff | | `reports/coverage/` |
| Q-PORT | Portabilité | Installation par `docker compose up` sur une 2ᵉ machine en < 15 min | Docker | | capture + temps |
