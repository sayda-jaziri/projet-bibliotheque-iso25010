"""Pages HTML (rendu serveur Jinja2). Jinja2 échappe automatiquement les variables -> pas de XSS.

Les pages réutilisent les mêmes fonctions métier que l'API (services/ et routes/) : une seule
implémentation des règles, testée une fois.
"""

from pathlib import Path

from fastapi import APIRouter, Depends, Form, Query, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app import schemas
from app.database import get_db
from app.models import (
    AuditLog,
    Auteur,
    Exemplaire,
    Livre,
    Pret,
    Reservation,
    Role,
    StatutPret,
    Utilisateur,
)
from app.routes import catalogue as api_catalogue
from app.routes import utilisateurs as api_utilisateurs
from app.routes.auth import authentifier, poser_cookie
from app.routes.catalogue import rechercher_livres
from app.routes.dashboard import calculer_indicateurs
from app.security import (
    COOKIE_NAME,
    PERSONNEL,
    creer_token,
    utilisateur_depuis_requete,
    verifier_csrf,
)
from app.services import prets as service_prets
from app.services.erreurs import IntrouvableError, RegleMetierError, TropDeTentativesError

router = APIRouter(include_in_schema=False, dependencies=[Depends(verifier_csrf)])
templates = Jinja2Templates(directory=str(Path(__file__).resolve().parent.parent / "templates"))

# Messages de confirmation : seuls des codes connus sont acceptés dans l'URL (pas de texte libre).
MESSAGES_OK = {
    "livre_cree": "Livre créé.",
    "livre_modifie": "Livre modifié.",
    "livre_supprime": "Livre supprimé.",
    "exemplaire_ajoute": "Exemplaire ajouté.",
    "pret_cree": "Prêt enregistré.",
    "pret_rendu": "Retour enregistré.",
    "pret_cloture": "Prêt clôturé.",
    "penalite_payee": "Pénalité marquée comme payée.",
    "retards_maj": "Statuts de retard mis à jour.",
    "reservation_creee": "Réservation enregistrée.",
    "reservation_annulee": "Réservation annulée.",
    "utilisateur_cree": "Utilisateur créé.",
    "role_modifie": "Rôle modifié.",
    "utilisateur_desactive": "Utilisateur désactivé.",
}
ERREURS_METIER = (RegleMetierError, IntrouvableError)


# =============================================================================== outils
def _page(request: Request, nom: str, utilisateur: Utilisateur | None,
          status_code: int = 200, **contexte) -> HTMLResponse:
    contexte["utilisateur"] = utilisateur
    contexte.setdefault("erreur", None)
    contexte["message_ok"] = MESSAGES_OK.get(request.query_params.get("ok", ""))
    return templates.TemplateResponse(request, nom, contexte, status_code=status_code)


def _rediriger(url: str, ok: str | None = None) -> RedirectResponse:
    cible = f"{url}?ok={ok}" if ok else url
    return RedirectResponse(cible, status_code=status.HTTP_303_SEE_OTHER)


def _vers_connexion() -> RedirectResponse:
    return RedirectResponse("/connexion", status_code=status.HTTP_303_SEE_OTHER)


def _acces(request: Request, db: Session, *roles: Role) -> tuple[Utilisateur | None, Response | None]:
    """(utilisateur, None) si autorisé ; sinon (…, réponse de refus ou de redirection)."""
    utilisateur = utilisateur_depuis_requete(request, db)
    if utilisateur is None:
        return None, _vers_connexion()
    if roles and utilisateur.role not in roles:
        return utilisateur, _page(request, "erreur.html", utilisateur, status.HTTP_403_FORBIDDEN,
                                  message="Accès refusé")
    return utilisateur, None


def _code_http(exc: Exception) -> int:
    if isinstance(exc, IntrouvableError):
        return status.HTTP_404_NOT_FOUND
    if isinstance(exc, ValidationError):
        return status.HTTP_422_UNPROCESSABLE_CONTENT
    return status.HTTP_409_CONFLICT


def _texte_erreur(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "Données invalides : " + "; ".join(
            f"{'.'.join(str(x) for x in e['loc'])} – {e['msg']}" for e in exc.errors()
        )
    return str(exc)


# =============================================================================== accueil / connexion
@router.api_route("/", methods=["GET", "HEAD"], response_class=HTMLResponse)  # HEAD : curl -I (TP3 D01)
def accueil(request: Request, db: Session = Depends(get_db)):
    return _page(request, "index.html", utilisateur_depuis_requete(request, db))


@router.get("/connexion", response_class=HTMLResponse)
def page_connexion(request: Request):
    return _page(request, "connexion.html", None)


@router.post("/connexion", response_class=HTMLResponse)
def connexion(request: Request, email: str = Form(max_length=255),
              mot_de_passe: str = Form(max_length=64), db: Session = Depends(get_db)):
    try:
        utilisateur = authentifier(db, email, mot_de_passe)
    except TropDeTentativesError as exc:
        return _page(request, "connexion.html", None, status.HTTP_429_TOO_MANY_REQUESTS, erreur=str(exc))
    if utilisateur is None:
        return _page(request, "connexion.html", None, status.HTTP_401_UNAUTHORIZED,
                     erreur="Echec de connexion")
    cible = "/tableau-de-bord" if utilisateur.role in PERSONNEL else "/catalogue"
    reponse = _rediriger(cible)
    poser_cookie(reponse, creer_token(utilisateur))
    return reponse


@router.get("/deconnexion")
def deconnexion():
    reponse = _rediriger("/")
    reponse.delete_cookie(COOKIE_NAME)
    return reponse


# =============================================================================== catalogue / livres
@router.get("/catalogue", response_class=HTMLResponse)
def catalogue(request: Request, q: str | None = Query(default=None, max_length=100),
              categorie: str | None = Query(default=None, max_length=80),
              auteur: str | None = Query(default=None, max_length=150),
              disponible: bool | None = None,
              page: int = Query(default=1, ge=1), db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db)
    if refus:
        return refus
    resultat = rechercher_livres(q=q, categorie=categorie, auteur=auteur, disponible=disponible,
                                 page=page, taille=20, db=db, _=utilisateur)
    return _page(request, "catalogue.html", utilisateur, q=q or "", categorie=categorie or "",
                 auteur=auteur or "", disponible=disponible, resultat=resultat,
                 personnel=utilisateur.role in PERSONNEL)


def _rendre_livre(request: Request, db: Session, utilisateur: Utilisateur, livre_id: schemas.Identifiant,
                  erreur: str | None = None, status_code: int = 200) -> HTMLResponse:
    livre = db.get(Livre, livre_id)
    if livre is None:
        return _page(request, "erreur.html", utilisateur, status.HTTP_404_NOT_FOUND,
                     message="Livre introuvable")
    adherents = []
    if utilisateur.role in PERSONNEL:
        adherents = db.scalars(
            select(Utilisateur).where(Utilisateur.role == Role.ADHERENT, Utilisateur.actif.is_(True))
            .order_by(Utilisateur.nom).limit(500)
        ).all()
    return _page(request, "livre.html", utilisateur, status_code, livre=livre, adherents=adherents,
                 personnel=utilisateur.role in PERSONNEL, erreur=erreur)


@router.get("/livres/nouveau", response_class=HTMLResponse)
def page_nouveau_livre(request: Request, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    return _page(request, "livre_form.html", utilisateur, livre=None,
                 auteurs=db.scalars(select(Auteur).order_by(Auteur.nom)).all(), valeurs={})


def _donnees_livre(db: Session, isbn: str, titre: str, categorie: str, annee: str,
                   auteur_ids: list[int], nouvel_auteur: str, acteur: Utilisateur) -> schemas.LivreIn:
    ids = list(auteur_ids)
    if nouvel_auteur.strip():
        auteur = api_catalogue.creer_auteur(schemas.AuteurIn(nom=nouvel_auteur.strip()), db=db,
                                            acteur=acteur)
        ids.append(auteur.id)
    return schemas.LivreIn(isbn=isbn, titre=titre, categorie=categorie,
                           annee=int(annee) if annee.strip() else None, auteur_ids=ids)


def _formulaire_livre_en_erreur(request, db, utilisateur, livre, exc, valeurs):
    return _page(request, "livre_form.html", utilisateur, _code_http(exc), livre=livre,
                 auteurs=db.scalars(select(Auteur).order_by(Auteur.nom)).all(),
                 valeurs=valeurs, erreur=_texte_erreur(exc))


@router.post("/livres/nouveau", response_class=HTMLResponse)
def creer_livre(request: Request, isbn: str = Form(max_length=17), titre: str = Form(max_length=255),
                categorie: str = Form(max_length=80), annee: str = Form(default="", max_length=4),
                auteur_ids: list[int] = Form(default=[]),
                nouvel_auteur: str = Form(default="", max_length=150),
                db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    valeurs = {"isbn": isbn, "titre": titre, "categorie": categorie, "annee": annee}
    try:
        donnees = _donnees_livre(db, isbn, titre, categorie, annee, auteur_ids, nouvel_auteur, utilisateur)
        livre = api_catalogue.creer_livre(donnees, db=db, acteur=utilisateur)
    except (*ERREURS_METIER, ValidationError, ValueError) as exc:
        db.rollback()
        if isinstance(exc, ValueError) and not isinstance(exc, ValidationError):
            exc = RegleMetierError("VAL", "Année invalide")
        return _formulaire_livre_en_erreur(request, db, utilisateur, None, exc, valeurs)
    return _rediriger(f"/livres/{livre.id}", "livre_cree")


@router.get("/livres/{livre_id}", response_class=HTMLResponse)
def fiche_livre(request: Request, livre_id: schemas.Identifiant, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db)
    if refus:
        return refus
    return _rendre_livre(request, db, utilisateur, livre_id)


@router.get("/livres/{livre_id}/modifier", response_class=HTMLResponse)
def page_modifier_livre(request: Request, livre_id: schemas.Identifiant, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    livre = db.get(Livre, livre_id)
    if livre is None:
        return _page(request, "erreur.html", utilisateur, 404, message="Livre introuvable")
    valeurs = {"isbn": livre.isbn, "titre": livre.titre, "categorie": livre.categorie,
               "annee": livre.annee or "", "auteur_ids": [a.id for a in livre.auteurs]}
    return _page(request, "livre_form.html", utilisateur, livre=livre,
                 auteurs=db.scalars(select(Auteur).order_by(Auteur.nom)).all(), valeurs=valeurs)


@router.post("/livres/{livre_id}/modifier", response_class=HTMLResponse)
def modifier_livre(request: Request, livre_id: schemas.Identifiant, isbn: str = Form(max_length=17),
                   titre: str = Form(max_length=255), categorie: str = Form(max_length=80),
                   annee: str = Form(default="", max_length=4), auteur_ids: list[int] = Form(default=[]),
                   nouvel_auteur: str = Form(default="", max_length=150), db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    valeurs = {"isbn": isbn, "titre": titre, "categorie": categorie, "annee": annee,
               "auteur_ids": auteur_ids}
    try:
        donnees = _donnees_livre(db, isbn, titre, categorie, annee, auteur_ids, nouvel_auteur, utilisateur)
        api_catalogue.modifier_livre(livre_id, donnees, db=db, acteur=utilisateur)
    except (*ERREURS_METIER, ValidationError, ValueError) as exc:
        db.rollback()
        if isinstance(exc, ValueError) and not isinstance(exc, ValidationError):
            exc = RegleMetierError("VAL", "Année invalide")
        return _formulaire_livre_en_erreur(request, db, utilisateur, db.get(Livre, livre_id), exc, valeurs)
    return _rediriger(f"/livres/{livre_id}", "livre_modifie")


@router.post("/livres/{livre_id}/supprimer")
def supprimer_livre(request: Request, livre_id: schemas.Identifiant, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    try:
        api_catalogue.supprimer_livre(livre_id, db=db, acteur=utilisateur)
    except ERREURS_METIER as exc:
        db.rollback()
        return _rendre_livre(request, db, utilisateur, livre_id, str(exc), _code_http(exc))
    return _rediriger("/catalogue", "livre_supprime")


@router.post("/livres/{livre_id}/exemplaires")
def ajouter_exemplaire(request: Request, livre_id: schemas.Identifiant, code: str = Form(max_length=40),
                       db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    try:
        api_catalogue.ajouter_exemplaire(livre_id, schemas.ExemplaireIn(code=code), db=db, acteur=utilisateur)
    except (*ERREURS_METIER, ValidationError) as exc:
        db.rollback()
        return _rendre_livre(request, db, utilisateur, livre_id, _texte_erreur(exc), _code_http(exc))
    return _rediriger(f"/livres/{livre_id}", "exemplaire_ajoute")


@router.post("/livres/{livre_id}/reserver")
def reserver(request: Request, livre_id: schemas.Identifiant, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, Role.ADHERENT)
    if refus:
        return refus
    try:
        service_prets.reserver(db, utilisateur, livre_id)
    except ERREURS_METIER as exc:
        return _rendre_livre(request, db, utilisateur, livre_id, str(exc), _code_http(exc))
    return _rediriger("/reservations", "reservation_creee")


# =============================================================================== prêts
def _rendre_prets(request: Request, db: Session, utilisateur: Utilisateur, statut: str | None = None,
                  erreur: str | None = None, status_code: int = 200) -> HTMLResponse:
    requete = (select(Pret).options(selectinload(Pret.adherent), selectinload(Pret.penalite),
                                    selectinload(Pret.exemplaire).selectinload(Exemplaire.livre))
               .order_by(Pret.id.desc()).limit(200))
    if utilisateur.role == Role.ADHERENT:
        requete = requete.where(Pret.adherent_id == utilisateur.id)
    statut_filtre = StatutPret(statut) if statut in StatutPret.__members__ else None
    if statut_filtre:
        requete = requete.where(Pret.statut == statut_filtre)
    return _page(request, "prets.html", utilisateur, status_code, prets=db.scalars(requete).all(),
                 statut=statut_filtre.value if statut_filtre else "", statuts=list(StatutPret),
                 personnel=utilisateur.role in PERSONNEL, erreur=erreur)


@router.get("/prets", response_class=HTMLResponse)
def page_prets(request: Request, statut: str | None = Query(default=None, max_length=20),
               db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db)
    if refus:
        return refus
    return _rendre_prets(request, db, utilisateur, statut)


@router.post("/prets")
def creer_pret(request: Request, adherent_id: int = Form(ge=1, le=schemas.ID_MAX),
               exemplaire_id: int = Form(ge=1, le=schemas.ID_MAX),
               db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    # On mémorise l'identifiant du livre AVANT la transaction : après un rollback, l'objet ORM peut
    # référencer une ligne supprimée entre-temps (défaut 500 « ObjectDeletedError » trouvé par ZAP).
    exemplaire = db.get(Exemplaire, exemplaire_id)
    livre_id = exemplaire.livre_id if exemplaire is not None else None
    try:
        service_prets.emprunter(db, adherent_id, exemplaire_id, utilisateur)
    except ERREURS_METIER as exc:
        if livre_id is not None:
            return _rendre_livre(request, db, utilisateur, livre_id, str(exc), _code_http(exc))
        return _rendre_prets(request, db, utilisateur, erreur=str(exc), status_code=_code_http(exc))
    return _rediriger("/prets", "pret_cree")


def _action_pret(request: Request, db: Session, action, ok: str):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    try:
        action(utilisateur)
    except ERREURS_METIER as exc:
        return _rendre_prets(request, db, utilisateur, erreur=str(exc), status_code=_code_http(exc))
    return _rediriger("/prets", ok)


@router.post("/prets/{pret_id}/retour")
def retour_pret(request: Request, pret_id: schemas.Identifiant, db: Session = Depends(get_db)):
    return _action_pret(request, db, lambda u: service_prets.retourner(db, pret_id, u), "pret_rendu")


@router.post("/prets/{pret_id}/cloture")
def cloture_pret(request: Request, pret_id: schemas.Identifiant, db: Session = Depends(get_db)):
    return _action_pret(request, db, lambda u: service_prets.cloturer(db, pret_id, u), "pret_cloture")


@router.post("/penalites/{penalite_id}/payer")
def payer_penalite(request: Request, penalite_id: schemas.Identifiant, db: Session = Depends(get_db)):
    return _action_pret(request, db, lambda u: service_prets.payer_penalite(db, penalite_id, u),
                        "penalite_payee")


@router.post("/prets/retards")
def maj_retards(request: Request, db: Session = Depends(get_db)):
    return _action_pret(request, db, lambda u: service_prets.marquer_retards(db, u), "retards_maj")


# =============================================================================== réservations
@router.get("/reservations", response_class=HTMLResponse)
def page_reservations(request: Request, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db)
    if refus:
        return refus
    requete = (select(Reservation)
               .options(selectinload(Reservation.livre), selectinload(Reservation.adherent))
               .order_by(Reservation.id.desc()).limit(200))
    if utilisateur.role == Role.ADHERENT:
        requete = requete.where(Reservation.adherent_id == utilisateur.id)
    return _page(request, "reservations.html", utilisateur, reservations=db.scalars(requete).all(),
                 personnel=utilisateur.role in PERSONNEL)


@router.post("/reservations/{reservation_id}/annuler")
def annuler_reservation(request: Request, reservation_id: schemas.Identifiant, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db)
    if refus:
        return refus
    try:
        service_prets.annuler_reservation(db, reservation_id, utilisateur)
    except ERREURS_METIER as exc:
        return _page(request, "erreur.html", utilisateur, _code_http(exc), message=str(exc))
    return _rediriger("/reservations", "reservation_annulee")


# =============================================================================== tableau de bord
@router.get("/tableau-de-bord", response_class=HTMLResponse)
def tableau_de_bord(request: Request, db: Session = Depends(get_db)):
    utilisateur, refus = _acces(request, db, *PERSONNEL)
    if refus:
        return refus
    return _page(request, "dashboard.html", utilisateur, indicateurs=calculer_indicateurs(db))


# =============================================================================== administration
def _rendre_utilisateurs(request, db, admin, erreur=None, status_code=200, valeurs=None):
    return _page(request, "utilisateurs.html", admin, status_code,
                 utilisateurs=db.scalars(select(Utilisateur).order_by(Utilisateur.id)).all(),
                 roles=list(Role), erreur=erreur, valeurs=valeurs or {})


@router.get("/admin/utilisateurs", response_class=HTMLResponse)
def page_utilisateurs(request: Request, db: Session = Depends(get_db)):
    admin, refus = _acces(request, db, Role.ADMIN)
    if refus:
        return refus
    return _rendre_utilisateurs(request, db, admin)


@router.post("/admin/utilisateurs")
def creer_utilisateur(request: Request, email: str = Form(max_length=255), nom: str = Form(max_length=120),
                      mot_de_passe: str = Form(max_length=64), role: str = Form(max_length=20),
                      db: Session = Depends(get_db)):
    admin, refus = _acces(request, db, Role.ADMIN)
    if refus:
        return refus
    try:
        donnees = schemas.UtilisateurIn(email=email, nom=nom, mot_de_passe=mot_de_passe, role=role)
        api_utilisateurs.creer(donnees, db=db, admin=admin)
    except (*ERREURS_METIER, ValidationError) as exc:
        db.rollback()
        return _rendre_utilisateurs(request, db, admin, _texte_erreur(exc), _code_http(exc),
                                    {"email": email, "nom": nom, "role": role})
    return _rediriger("/admin/utilisateurs", "utilisateur_cree")


@router.post("/admin/utilisateurs/{utilisateur_id}/role")
def changer_role(request: Request, utilisateur_id: schemas.Identifiant, role: str = Form(max_length=20),
                 db: Session = Depends(get_db)):
    admin, refus = _acces(request, db, Role.ADMIN)
    if refus:
        return refus
    try:
        api_utilisateurs.changer_role(utilisateur_id, schemas.RoleIn(role=role), db=db, admin=admin)
    except (*ERREURS_METIER, ValidationError) as exc:
        return _rendre_utilisateurs(request, db, admin, _texte_erreur(exc), _code_http(exc))
    return _rediriger("/admin/utilisateurs", "role_modifie")


@router.post("/admin/utilisateurs/{utilisateur_id}/desactiver")
def desactiver_utilisateur(request: Request, utilisateur_id: schemas.Identifiant,
                           db: Session = Depends(get_db)):
    admin, refus = _acces(request, db, Role.ADMIN)
    if refus:
        return refus
    try:
        api_utilisateurs.desactiver(utilisateur_id, db=db, admin=admin)
    except ERREURS_METIER as exc:
        return _rendre_utilisateurs(request, db, admin, str(exc), _code_http(exc))
    return _rediriger("/admin/utilisateurs", "utilisateur_desactive")


@router.get("/admin/audit", response_class=HTMLResponse)
def page_audit(request: Request, action: str | None = Query(default=None, max_length=50),
               page: int = Query(default=1, ge=1), db: Session = Depends(get_db)):
    admin, refus = _acces(request, db, Role.ADMIN)
    if refus:
        return refus
    taille = 50
    requete = select(AuditLog)
    if action:
        requete = requete.where(AuditLog.action == action)
    total = db.scalar(select(func.count()).select_from(requete.subquery()))
    lignes = db.scalars(requete.order_by(AuditLog.id.desc()).offset((page - 1) * taille).limit(taille)).all()
    noms = dict(db.execute(select(Utilisateur.id, Utilisateur.nom)).all())
    actions = db.scalars(select(AuditLog.action).distinct().order_by(AuditLog.action)).all()
    return _page(request, "audit.html", admin, lignes=lignes, noms=noms, actions=actions,
                 action=action or "", page=page, total=total, taille=taille)
