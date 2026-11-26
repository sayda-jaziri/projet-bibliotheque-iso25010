# Tests API (Postman / Newman)

À faire par le groupe :

1. Lancer l'application (`docker compose up`), puis dans Postman importer `http://localhost:8000/openapi.json`.
2. Créer un environnement `local` avec `base_url = http://localhost:8000` et une requête de login
   qui enregistre le token : `pm.environment.set("token", pm.response.json().access_token)`.
3. Pour chaque endpoint, ajouter des tests : code HTTP, structure JSON, temps de réponse :
   ```js
   pm.test("201 Created", () => pm.response.to.have.status(201));
   pm.test("< 500 ms", () => pm.expect(pm.response.responseTime).to.be.below(500));
   ```
4. Exporter la collection et l'environnement dans ce dossier :
   `bibliotheque.postman_collection.json`, `local.postman_environment.json`.
5. Exécuter :
   ```
   npm install -g newman newman-reporter-htmlextra
   newman run tests/api/bibliotheque.postman_collection.json -e tests/api/local.postman_environment.json -r cli,htmlextra --reporter-htmlextra-export reports/newman.html
   ```
