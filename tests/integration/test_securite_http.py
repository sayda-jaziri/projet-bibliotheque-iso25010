"""Reprise automatisée des tests manuels D01–D07 du TP3 (DAST) sur notre application.

Ces tests ne remplacent pas le scan OWASP ZAP : ils empêchent les régressions entre deux scans.
"""

from tests.conftest import MDP_TEST


def test_D01_entetes_de_securite_presents(client):
    r = client.get("/")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-frame-options"] == "DENY"
    assert r.headers["x-content-type-options"] == "nosniff"


def test_D01_D02_curl_head_et_pas_de_version_serveur(client):
    r = client.head("/")
    assert r.status_code == 200
    assert r.headers["x-frame-options"] == "DENY"
    assert "server" not in r.headers


def test_docs_api_servie_en_local_sans_cdn_ni_script_inline(client):
    """Correction des alertes ZAP sur /docs (CSP unsafe-inline, SRI, script inter-domaines)."""
    r = client.get("/docs")
    assert r.status_code == 200
    assert "unsafe-inline" not in r.headers["content-security-policy"]
    assert "cdn." not in r.text and "http" not in r.text.split("<body>")[1]
    assert "<script>" not in r.text  # uniquement des <script src="/static/...">
    assert client.get("/static/swagger/swagger-ui-bundle.js").status_code == 200
    assert client.get("/static/swagger/init.js").status_code == 200


def test_D01_entetes_aussi_sur_l_api_et_les_erreurs_metier(client):
    r = client.get("/api/livres")  # 401
    assert r.headers["x-frame-options"] == "DENY"


def _connecter(client, adherent):
    client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST},
                follow_redirects=False)


def test_D03_xss_reflechi_echappe(client, adherent):
    _connecter(client, adherent)
    r = client.get("/catalogue", params={"q": "<script>alert(1)</script>"})
    assert r.status_code == 200
    assert "<script>alert(1)</script>" not in r.text
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in r.text


def test_D04_connexion_formulaire_injection_sql(client, adherent):
    r = client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": "' OR '1'='1"},
                    follow_redirects=False)
    assert r.status_code == 401 and "Echec de connexion" in r.text


def test_D06_pas_de_trace_technique(client, h_biblio):
    r = client.get("/api/prets/abc", headers=h_biblio)  # id non entier
    assert r.status_code == 422
    assert "Traceback" not in r.text and "sqlalchemy" not in r.text.lower()


def test_D07_cookie_httponly_samesite_formulaire(client, adherent):
    r = client.post("/connexion", data={"email": "adh@test.tn", "mot_de_passe": MDP_TEST},
                    follow_redirects=False)
    assert r.status_code == 303
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie


def test_pages_protegees_redirigent_vers_connexion(client):
    r = client.get("/catalogue", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"] == "/connexion"


def test_adherent_refuse_sur_tableau_de_bord_html(client, adherent):
    _connecter(client, adherent)
    assert client.get("/tableau-de-bord").status_code == 403
