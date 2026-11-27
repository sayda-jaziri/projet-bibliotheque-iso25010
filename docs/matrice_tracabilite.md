# Matrice de traçabilité – exigence → implémentation → test → outil → résultat → preuve

> Résultats issus d'exécutions **réelles** du 26/11/2026. Les numéros de figure renvoient au rapport
> `docs/rapport_final_ISO25010.md` ; chaque figure cite son journal brut dans `reports/logs/`.

## Exigences fonctionnelles, règles métier et qualité

| ID | Exigence | Implémentation | Test(s) | Outil | Résultat | Preuve |
|---|---|---|---|---|---|---|
| RM1 | Max 3 prêts en cours | `regles.verifier_emprunt` | `test_RM1_*` (unit), `test_RM1_quatrieme_pret_refuse`, `test_pret_refuse_affiche_regle_sur_la_fiche` | pytest | réussis | Fig. 1, 2 |
| RM2 | Prêt de 14 jours, puis EN_RETARD | `regles.date_retour_prevue`, `prets.marquer_retards` | `test_RM2_*`, Newman « RM2 : 14 jours », S4 | pytest, Newman, Playwright | réussis | Fig. 1, 5, 11 |
| RM3 | 0,5 DT/jour, plafond 20 DT | `regles.calculer_penalite` | `test_RM3_*` (7 valeurs limites), `test_workflow_pret_complet_par_les_pages` (20,0 DT) | pytest | réussis | Fig. 1, 2 |
| RM4 | Pas d'emprunt si pénalité impayée | `regles.verifier_emprunt` | `test_RM4_*`, `test_RM2_RM3_RM4_retard_penalite_puis_blocage` | pytest | réussis | Fig. 1, 2 |
| RM5 | Un exemplaire, un emprunteur | `verifier_emprunt` + `FOR UPDATE` | `test_RM5_*`, `test_emprunts_repetes_…`, Newman « RM5 » | pytest, Newman | réussis | Fig. 2, 5, 21 |
| RM6 | ISBN-13 valide et unique ; email, code uniques | `regles.isbn13_valide`, routes | `test_RM6_*`, Newman « RM6 », `test_admin_cree_utilisateur_et_email_unique` | pytest, Newman | réussis | Fig. 1, 5 |
| RM7 | Réservation seulement si indisponible | `regles.verifier_reservation`, `prets.reserver` | `test_RM7_*`, `test_reservation_par_page`, S8 | pytest, Playwright | réussis | Fig. 2, 14 |
| WF1 | Transitions autorisées uniquement | `regles.verifier_transition` | `test_WF1_*` (9 cas), Newman « WF1 », S5 | pytest, Newman, Playwright | réussis | Fig. 1, 5, 12 |
| WF2 | Clôture impossible si pénalité impayée | `prets.cloturer` | `test_RM2_RM3_RM4_…`, `test_workflow_pret_complet_par_les_pages` | pytest | réussis | Fig. 2 |
| EF1 | Authentification + 3 rôles | `security.py`, `require_role` | `test_auth_roles.py` (14), S1, S6, Newman dossier 01/03 | pytest, Playwright, Newman | réussis | Fig. 2, 8, 13 |
| EF2 | CRUD ≥ 4 entités liées | `routes/catalogue.py`, `utilisateurs.py`, `pages.py` | `test_crud_complet_livre`, `test_crud_auteur`, `test_exemplaires`, S3, Newman dossier 02 | pytest, Playwright, Newman | réussis | Fig. 2, 10 |
| EF3 | Workflow à statuts | `services/prets.py` | WF1, WF2, S4–S5 | pytest, Playwright | réussis | Fig. 11, 12 |
| EF4 | Tableau de bord + filtres | `dashboard.calculer_indicateurs` | `test_dashboard_indicateurs`, S1, Newman « Tableau de bord » | pytest, Playwright, Newman | réussis | Fig. 8 |
| EF5 | Recherche/pagination à fort volume | `catalogue.rechercher_livres` | `test_recherche_pagination_et_filtres`, S2, Locust (10 000 livres) | pytest, Playwright, Locust | réussis ; p95 35 ms | Fig. 9, 18 |
| EF6 | Journal d'audit | `services/audit.py`, `/admin/audit` | `test_changement_de_role_journalise`, `test_page_audit_et_filtre`, S9 | pytest, Playwright | réussis | Fig. 15 |
| Q-PERF | p95 < 500 ms à 20 utilisateurs | index SQL, pagination, 2 workers | `locustfile.py` | Locust | p95 40 ms, 0 échec | Fig. 18–19 |
| Q-COMP | ≥ 2 navigateurs | HTML/CSS standard | `test_parcours.py` | Playwright | Edge 9/9, Chrome 9/9 | Fig. 7, 37 |
| Q-UTIL | Accessibilité de base | labels, rôles ARIA, focus, ordre des titres | `test_accessibilite.py` | axe-core | 0 violation | Fig. 16 |
| Q-FIA | Pas de perte / reprise | transactions, 503, `pool_pre_ping` | `tests/reliability`, `fiabilite_docker.py` | pytest, Docker | 6/6 ; 10/10 | Fig. 21–22 |
| Q-SEC-1 | Accès par rôle | `require_role`, `_acces` | tests 403, S6 | pytest, Playwright | réussis | Fig. 13 |
| Q-SEC-2 | Anti force brute | `LimiteurConnexion` | `test_SEC_blocage_*` | pytest | réussis | Fig. 2 |
| Q-SEC-3 | Anti-CSRF | `verifier_csrf`, `_csrf.html` | `test_csrf.py` (10) | pytest, ZAP | réussis ; alerte ZAP supprimée | Fig. 27–28 |
| Q-SEC-4 | 0 vulnérabilité SAST | — | Bandit | Bandit | 0 | Fig. 23 |
| Q-SEC-5 | 0 CVE connue | dépendances à jour | pip-audit | pip-audit | 0 (30 paquets) | Fig. 26 |
| Q-SEC-6 | 0 alerte DAST High/Medium confirmée | corrections CSRF, CSP, 500 | ZAP baseline/full/API | OWASP ZAP | 0 confirmée (faux positifs justifiés) | Fig. 27–36 |
| Q-MAIN | Couverture ≥ 80 %, complexité ≤ 10, 0 erreur lint | couches, fonctions pures | coverage, radon, Ruff | coverage.py, radon, Ruff | 92 % ; max 9 ; 0 | Fig. 45–49 |
| Q-PORT | Installation reproductible | Dockerfile, Compose, variables | build `--no-cache`, volume vide | Docker | réussi | Fig. 41–44 |


## Synthèse par caractéristique ISO/IEC 25010

| Caractéristique | Exigence (mesurable) | Test | Outil | Résultat obtenu | Statut | Preuve |
|---|---|---|---|---|:---:|---|
| **Aptitude fonctionnelle** | Toutes les fonctions du §4 implémentées et exactes ; RM1–RM7 respectées | 43 unitaires, 104 intégration, 32 requêtes API, 9 scénarios E2E | pytest, Newman, Playwright | 153/153 pytest, 152/152 assertions, 9/9 E2E (Edge) | **Conforme** | Fig. 1–15 |
| **Efficacité de performance** | p95 < 500 ms à 20 utilisateurs simultanés, 0 % d'erreur, 10 000 livres | Charge 2 min, 8 types de requêtes | Locust | p95 global 40 ms, p95 max par requête 340 ms (login), 0 échec, 12,5 req/s | **Conforme** | Fig. 18–20 |
| **Compatibilité** | ≥ 2 navigateurs ; coexistence avec des systèmes tiers | 9 scénarios E2E par navigateur ; API consommée par Newman, Locust, ZAP | Playwright (Edge, Chrome) | Edge 9/9, Chrome 9/9 ; Firefox non exécutable sur ce poste | **Conforme** (2 navigateurs) | Fig. 7, 37–40 |
| **Facilité d'utilisation** | Parcours des 3 rôles validés ; accessibilité de base (0 violation grave) | Recette automatisée des parcours ; audit WCAG sur 10 pages | Playwright, axe-core | Parcours conformes ; **0 violation axe** (toutes gravités) | **Conforme** – SUS non réalisé | Fig. 8–17 |
| **Fiabilité** | Pas de perte ni d'incohérence en cas d'erreur/panne ; reprise correcte | Rollback, rejeu, panne BDD (503) ; panne PostgreSQL réelle | pytest, Docker | 6/6 tests ; 10/10 vérifications réelles (reconnexion auto, données conservées) | **Conforme** | Fig. 21–22, 30–31, 34 |
| **Sécurité** | Authentification robuste, contrôle d'accès par rôle, absence de failles connues (OWASP Top 10) | Tests 401/403, CSRF, force brute, D01–D07 ; SAST ; SCA ; DAST ×3 | pytest, Bandit, pip-audit, OWASP ZAP | Bandit 0 ; pip-audit 0 CVE (30 paquets) ; ZAP : 0 High/Medium confirmée après corrections | **Conforme** | Fig. 13, 23–36 |
| **Maintenabilité** | Code en couches, complexité maîtrisée (≤ 10), couverture mesurée (≥ 80 %) | Analyse statique, couverture, complexité, indice MI | Ruff, coverage.py, radon | Ruff 0 ; couverture 92 % ; complexité moyenne A (1,97), max B (9) ; MI rang A partout | **Conforme** – duplication non mesurée | Fig. 3, 45–49 |
| **Portabilité** | Installation reproductible sur une autre machine (conteneur) | Construction sans cache + démarrage sur volume vide | Docker Compose | Construction et démarrage réussis, données chargées, application accessible | **Conforme** sur environnement neuf – 2ᵉ machine à faire | Fig. 41–44 |

