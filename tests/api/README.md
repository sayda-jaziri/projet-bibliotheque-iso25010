# Tests API (Postman / Newman)

- `bibliotheque.postman_collection.json` : 32 requêtes, 5 dossiers (authentification, catalogue,
  utilisateurs et rôles, workflow du prêt, tableau de bord et audit).
- Tests globaux appliqués à **chaque** réponse : temps < 500 ms, en-têtes de sécurité, absence d'en-tête `Server`.
- `local.postman_environment.json` : URL et comptes de démonstration (valeurs de test du `scripts/seed.py`).

## Exécution

```powershell
npm install -g newman newman-reporter-htmlextra
newman run tests/api/bibliotheque.postman_collection.json -e tests/api/local.postman_environment.json `
  --env-var base_url=http://localhost:8001 -r cli,htmlextra,junit `
  --reporter-htmlextra-export reports/api/newman.html --reporter-junit-export reports/api/newman-junit.xml
```

La collection est rejouable : elle crée ses propres données (ISBN unique calculé, adhérent unique).
Remarque : la requête « Accès sans token ni cookie » est placée **avant** tout login, car Newman
conserve les cookies de session entre les requêtes.
