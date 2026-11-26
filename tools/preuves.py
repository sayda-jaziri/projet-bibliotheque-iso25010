"""Outils de génération de PREUVES (captures d'écran) pour le rapport ISO 25010.

Principe d'honnêteté : rien n'est simulé.
- `commande` exécute RÉELLEMENT une commande, enregistre la sortie brute complète dans
  reports/logs/<nom>.log (avec date, répertoire, code de sortie), puis réalise une capture
  d'écran de cette sortie affichée dans un rendu « terminal » (Microsoft Edge via Playwright).
- `page` réalise une capture d'écran d'une page web ou d'un rapport HTML réel (fichier local ou URL).

Usage :
    python tools/preuves.py commande --nom 06_securite/01_bandit --titre "SAST – Bandit" -- bandit -r app
    python tools/preuves.py page --nom 07_maintenabilite/02_couverture --url reports/coverage/index.html
"""

import argparse
import html
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
CAPTURES = RACINE / "reports" / "screenshots"
LOGS = RACINE / "reports" / "logs"
NAVIGATEUR = os.getenv("PREUVES_NAVIGATEUR", "msedge")  # navigateur installé, aucun téléchargement

GABARIT = """<!doctype html><html lang="fr"><head><meta charset="utf-8"><style>
body{{margin:0;background:#0c0c0c;font:14px/1.45 Consolas,'Cascadia Mono',monospace;color:#cccccc}}
.barre{{background:#1f1f1f;color:#fff;padding:8px 14px;font:13px 'Segoe UI',sans-serif;
display:flex;justify-content:space-between}}
.barre b{{color:#7dd3fc}} pre{{margin:0;padding:14px 16px;white-space:pre-wrap;word-break:break-word}}
.invite{{color:#f9f1a5}} .cmd{{color:#fff;font-weight:bold}}
.pied{{padding:8px 16px 14px;color:#8b949e;border-top:1px solid #333}}
.ok{{color:#16c60c}} .ko{{color:#e74856}} .coupe{{color:#8b949e;font-style:italic}}
</style></head><body>
<div class="barre"><span><b>{titre}</b></span><span>Windows PowerShell — {date}</span></div>
<pre><span class="invite">PS {cwd}&gt;</span> <span class="cmd">{commande}</span>
{coupe}{sortie}</pre>
<div class="pied">Code de sortie : <span class="{classe}">{code}</span> · durée {duree:.1f} s ·
sortie complète : reports/logs/{log}</div></body></html>"""


def _capturer_html(contenu: str, png: Path, largeur: int = 1200) -> None:
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        nav = p.chromium.launch(channel=NAVIGATEUR)
        page = nav.new_page(viewport={"width": largeur, "height": 400}, device_scale_factor=1)
        page.set_content(contenu)
        png.parent.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(png), full_page=True)
        nav.close()


def commande(nom: str, titre: str, cmd: list[str], dernieres: int, env_extra: dict | None = None) -> int:
    debut = datetime.now()
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "NO_COLOR": "1", **(env_extra or {})}
    env["PATH"] = str(RACINE / ".venv" / "Scripts") + os.pathsep + env.get("PATH", "")
    texte_cmd = " ".join(cmd)
    proc = subprocess.run(  # noqa: S602 - outil local de preuve, commande fournie par le testeur
        texte_cmd, shell=True, cwd=RACINE, capture_output=True, env=env,  # nosec B602
    )
    duree = (datetime.now() - debut).total_seconds()
    sortie = (proc.stdout + proc.stderr).decode("utf-8", errors="replace").replace("\r\n", "\n")

    log = LOGS / f"{nom}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(
        f"# Commande : {texte_cmd}\n# Répertoire : {RACINE}\n# Date : {debut:%Y-%m-%d %H:%M:%S}\n"
        f"# Code de sortie : {proc.returncode}\n# Durée : {duree:.1f} s\n\n{sortie}",
        encoding="utf-8",
    )

    meta = {"titre": titre, "commande": texte_cmd, "date": f"{debut:%d/%m/%Y %H:%M:%S}",
            "code": proc.returncode, "duree": duree, "dernieres": dernieres}
    log.with_suffix(".json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
    print(sortie[-3000:])
    try:
        rendre(nom)
    except ImportError:
        print(f"[preuve] Playwright absent : capture de {nom} différée (python tools/preuves.py rendre)")
    print(f"[preuve] {nom} – code de sortie {proc.returncode} – {duree:.1f} s")
    return proc.returncode


def rendre(nom: str) -> None:
    """Capture d'écran de la sortie RÉELLE enregistrée dans reports/logs/<nom>.log."""
    log = LOGS / f"{nom}.log"
    meta = json.loads(log.with_suffix(".json").read_text(encoding="utf-8"))
    brut = log.read_text(encoding="utf-8")
    sortie = brut.split("\n\n", 1)[1] if "\n\n" in brut else brut
    lignes = sortie.rstrip("\n").split("\n")
    coupe = ""
    dernieres = meta["dernieres"]
    if dernieres and len(lignes) > dernieres:
        coupe = (f'<span class="coupe">[… {len(lignes) - dernieres} lignes précédentes non affichées '
                 f"– voir le log complet …]</span>\n")
        lignes = lignes[-dernieres:]
    contenu = GABARIT.format(
        titre=html.escape(meta["titre"]), date=meta["date"], cwd=html.escape(str(RACINE)),
        commande=html.escape(meta["commande"]), coupe=coupe, sortie=html.escape("\n".join(lignes)),
        classe="ok" if meta["code"] == 0 else "ko", code=meta["code"], duree=meta["duree"],
        log=html.escape(f"{nom}.log"),
    )
    _capturer_html(contenu, CAPTURES / f"{nom}.png")
    print(f"[preuve] capture {nom}.png")


def page(nom: str, url: str, largeur: int, hauteur: int, pleine: bool, attente: int) -> None:
    from playwright.sync_api import sync_playwright

    if "://" not in url:
        url = (RACINE / url).resolve().as_uri()
    with sync_playwright() as p:
        nav = p.chromium.launch(channel=NAVIGATEUR)
        pg = nav.new_page(viewport={"width": largeur, "height": hauteur})
        pg.goto(url, wait_until="networkidle")
        pg.wait_for_timeout(attente)
        png = CAPTURES / f"{nom}.png"
        png.parent.mkdir(parents=True, exist_ok=True)
        pg.screenshot(path=str(png), full_page=pleine)
        nav.close()
    print(f"[preuve] {nom}.png <- {url}")


def main() -> int:
    p = argparse.ArgumentParser()
    sous = p.add_subparsers(dest="mode", required=True)
    c = sous.add_parser("commande")
    c.add_argument("--nom", required=True)
    c.add_argument("--titre", required=True)
    c.add_argument("--dernieres", type=int, default=60, help="lignes affichées sur la capture (0 = toutes)")
    c.add_argument("cmd", nargs=argparse.REMAINDER)
    g = sous.add_parser("page")
    g.add_argument("--nom", required=True)
    g.add_argument("--url", required=True)
    g.add_argument("--largeur", type=int, default=1366)
    g.add_argument("--hauteur", type=int, default=800)
    g.add_argument("--pleine", action="store_true")
    g.add_argument("--attente", type=int, default=500)
    r = sous.add_parser("rendre", help="génère les captures des logs qui n'en ont pas encore")
    r.add_argument("--tout", action="store_true", help="régénérer aussi celles qui existent")
    a = p.parse_args()
    if a.mode == "commande":
        cmd = a.cmd[1:] if a.cmd and a.cmd[0] == "--" else a.cmd
        return commande(a.nom, a.titre, cmd, a.dernieres)
    if a.mode == "rendre":
        for meta in sorted(LOGS.rglob("*.json")):
            nom = meta.relative_to(LOGS).with_suffix("").as_posix()
            if a.tout or not (CAPTURES / f"{nom}.png").exists():
                rendre(nom)
        return 0
    page(a.nom, a.url, a.largeur, a.hauteur, a.pleine, a.attente)
    return 0


if __name__ == "__main__":
    sys.exit(main())
