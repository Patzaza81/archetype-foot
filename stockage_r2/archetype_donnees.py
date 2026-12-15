"""Prototype HORS LIGNE de la couche de données externe (mission 2, préparation R2). Branché sur RIEN.

Principe (voir stockage_r2/CONCEPTION_R2.md) :
  - objets immuables adressés par leur SHA-256 : `objets/sha256/<2 premiers>/<sha256>` ; jamais réécrits ;
  - catalogue versionné : `catalogues/<version>.json` (immuable) + pointeur `pointeur/courant.json` changé seulement par
    écriture conditionnelle (on doit présenter la version qu'on a lue : sinon Conflit, jamais d'écrasement silencieux) ;
  - matérialisation aux chemins ACTUELS avant un passage (les lecteurs existants lisent les mêmes fichiers qu'aujourd'hui),
    publication après le passage ;
  - stockage indisponible : copie du cache local vérifiée par SHA-256, sinon PAS DE DONNÉES = PAS DE GO (exception, aucun moteur
    ne tourne sur des données partielles).

Le stockage est une interface (`Stockage`) : `StockageDossier` (disque local, pour les tests) l'implémente ici ; un stockage R2
(API S3) l'implémenterait avec les mêmes garanties. Aucun secret ici : les identifiants viendraient des secrets GitHub Actions.
"""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

SCHEMA_CATALOGUE = 1
POINTEUR = "pointeur/courant.json"   # hors des préfixes verrouillés (objets/, catalogues/) : seul objet réécrit


class Conflit(Exception):
    """Écriture refusée : l'objet existe déjà avec un autre contenu, ou le catalogue a changé depuis sa lecture."""


class Indisponible(Exception):
    """Le stockage ne répond pas."""


class PasDeDonnees(Exception):
    """Un fichier exigé n'a pu être obtenu ni du stockage ni du cache : le passage ne doit pas continuer (NO GO)."""


class Corrompu(Exception):
    """Contenu reçu dont le SHA-256 ne correspond pas au catalogue."""


def sha256(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


def cle_objet(empreinte: str) -> str:
    return f"objets/sha256/{empreinte[:2]}/{empreinte}"


def ecrire_atomique(chemin: str, octets: bytes) -> None:
    """Écrit à côté puis renomme : un lecteur voit l'ancien fichier entier ou le nouveau entier, jamais un fichier coupé."""
    dossier = os.path.dirname(chemin) or "."
    os.makedirs(dossier, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dossier, prefix=".tmp-")
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(octets)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, chemin)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


# ─────────── stockage ───────────

class Stockage:
    def lire(self, cle: str) -> bytes: ...
    def ecrire_si_absent(self, cle: str, octets: bytes) -> bool: ...          # False si déjà là avec le même contenu
    def version(self, cle: str) -> str | None: ...                           # étiquette de version (ETag), None si absent
    def ecrire_si_version(self, cle: str, octets: bytes, attendue: str | None) -> str: ...


class StockageDossier(Stockage):
    """Stockage sur disque (tests). `panne=True` simule un R2 injoignable."""

    def __init__(self, racine: str):
        self.racine = racine
        self.panne = False

    def _p(self, cle):
        if self.panne:
            raise Indisponible("stockage injoignable (simulation)")
        if cle.startswith("/") or ".." in cle.split("/"):
            raise ValueError(cle)
        return os.path.join(self.racine, *cle.split("/"))

    def lire(self, cle):
        p = self._p(cle)
        if not os.path.exists(p):
            raise KeyError(cle)
        with open(p, "rb") as fh:
            return fh.read()

    def ecrire_si_absent(self, cle, octets):
        p = self._p(cle)
        if os.path.exists(p):
            with open(p, "rb") as fh:
                if fh.read() != octets:
                    raise Conflit(f"{cle} existe déjà avec un autre contenu (objet immuable)")
            return False
        ecrire_atomique(p, octets)
        return True

    def version(self, cle):
        p = self._p(cle)
        if not os.path.exists(p):
            return None
        with open(p, "rb") as fh:
            return sha256(fh.read())

    def ecrire_si_version(self, cle, octets, attendue):
        if self.version(cle) != attendue:
            raise Conflit(f"{cle} a changé depuis sa lecture")
        ecrire_atomique(self._p(cle), octets)
        return sha256(octets)


# ─────────── catalogue ───────────

@dataclass
class Entree:
    chemin: str            # identifiant logique = chemin actuel dans le dépôt (les lecteurs ne changent pas)
    sha256: str
    taille: int
    version: int           # 1, 2, 3… pour ce chemin
    immuable: bool = False # journal ou archive fermés : une nouvelle version est refusée
    schema: int | None = None
    produit_par: str = ""


@dataclass
class Catalogue:
    version: str = ""
    parent: str | None = None
    schema: int = SCHEMA_CATALOGUE
    cree_le: str = ""
    produit_par: str = ""
    entrees: dict[str, Entree] = field(default_factory=dict)

    def octets(self) -> bytes:
        d = asdict(self)
        return (json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n").encode("utf-8")

    @classmethod
    def depuis(cls, octets: bytes) -> "Catalogue":
        d = json.loads(octets)
        if d.get("schema") != SCHEMA_CATALOGUE:
            raise ValueError(f"schéma de catalogue inconnu : {d.get('schema')}")
        d["entrees"] = {k: Entree(**v) for k, v in d["entrees"].items()}
        return cls(**d)


def lire_courant(stockage: Stockage) -> tuple[Catalogue, str | None]:
    """Catalogue courant et étiquette du pointeur (None si aucun catalogue encore)."""
    etiquette = stockage.version(POINTEUR)
    if etiquette is None:
        return Catalogue(), None
    nom = json.loads(stockage.lire(POINTEUR))["catalogue"]
    octets = stockage.lire(nom)
    return Catalogue.depuis(octets), etiquette


# ─────────── matérialisation (avant un passage) ───────────

def _cache(cache: str | None, empreinte: str) -> str | None:
    return os.path.join(cache, empreinte[:2], empreinte) if cache else None


def materialiser(stockage: Stockage, travail: str, cache: str | None = None, chemins: list[str] | None = None,
                 catalogue_secours: Catalogue | None = None) -> dict:
    """Pose chaque fichier du catalogue à son chemin actuel sous `travail`, vérifié par SHA-256.

    Ordre : fichier déjà présent et identique > cache local > stockage. Stockage injoignable : on continue avec le cache
    (et `catalogue_secours`, dernier catalogue connu) ; tout fichier exigé introuvable = PasDeDonnees (NO GO).
    """
    try:
        catalogue, _ = lire_courant(stockage)
        source_catalogue = "stockage"
    except Indisponible:
        if catalogue_secours is None:
            raise PasDeDonnees("stockage injoignable et aucun catalogue de secours")
        catalogue, source_catalogue = catalogue_secours, "secours"
    voulus = chemins if chemins is not None else sorted(catalogue.entrees)
    rapport = {"catalogue": catalogue.version, "source_catalogue": source_catalogue,
               "deja_la": [], "cache": [], "stockage": [], "manquants": []}
    for chemin in voulus:
        e = catalogue.entrees.get(chemin)
        if e is None:
            rapport["manquants"].append(chemin)
            continue
        cible = os.path.join(travail, *chemin.split("/"))
        if os.path.exists(cible) and sha256(open(cible, "rb").read()) == e.sha256:
            rapport["deja_la"].append(chemin)
            continue
        octets, origine = None, None
        pc = _cache(cache, e.sha256)
        if pc and os.path.exists(pc):
            c = open(pc, "rb").read()
            if sha256(c) == e.sha256:
                octets, origine = c, "cache"
        if octets is None:
            try:
                c = stockage.lire(cle_objet(e.sha256))
            except (Indisponible, KeyError):
                rapport["manquants"].append(chemin)
                continue
            if sha256(c) != e.sha256:
                raise Corrompu(f"{chemin} : SHA-256 reçu différent du catalogue")
            octets, origine = c, "stockage"
            if pc:
                ecrire_atomique(pc, octets)
        ecrire_atomique(cible, octets)
        rapport[origine].append(chemin)
    if rapport["manquants"]:
        raise PasDeDonnees(f"fichiers introuvables : {rapport['manquants']}")
    return rapport


# ─────────── publication (après un passage) ───────────

def publier(stockage: Stockage, travail: str, chemins: list[str], produit_par: str, base: Catalogue | None = None,
            immuables: set[str] = frozenset(), maintenant: datetime | None = None) -> Catalogue | None:
    """Publie les fichiers de `chemins` qui ont changé. Nouveau catalogue immuable + pointeur changé sous condition.

    Rien d'écrasé en silence : objet existant avec un autre contenu = Conflit ; catalogue changé par un autre passage
    depuis la lecture = Conflit (le passage relit, compare, et ne republie que si ses fichiers n'ont pas été changés entre-temps) ;
    nouvelle version d'un fichier immuable = Conflit ; `base` = catalogue lu au début du passage : si un fichier que ce passage
    change a été changé par un autre passage depuis `base`, Conflit (sa version n'est jamais remplacée sans être vue).
    """
    courant, etiquette = lire_courant(stockage)
    nouvelles = {}
    for chemin in chemins:
        octets = open(os.path.join(travail, *chemin.split("/")), "rb").read()
        h = sha256(octets)
        ancien = courant.entrees.get(chemin)
        if ancien and ancien.sha256 == h:
            continue
        if base is not None:
            vu = base.entrees.get(chemin)
            if (vu.sha256 if vu else None) != (ancien.sha256 if ancien else None):
                raise Conflit(f"{chemin} a été changé par un autre passage ({ancien.produit_par if ancien else '?'}) "
                              f"depuis la lecture du catalogue {base.version}")
        if ancien and ancien.immuable:
            raise Conflit(f"{chemin} est immuable (version {ancien.version}) : nouvelle version refusée")
        stockage.ecrire_si_absent(cle_objet(h), octets)
        nouvelles[chemin] = Entree(chemin, h, len(octets), (ancien.version + 1) if ancien else 1,
                                   immuable=chemin in immuables, produit_par=produit_par)
    if not nouvelles:
        return None
    t = (maintenant or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%S%fZ")
    cat = Catalogue(version=f"{t}-{sha256(produit_par.encode())[:8]}", parent=courant.version or None,
                    cree_le=t, produit_par=produit_par, entrees={**courant.entrees, **nouvelles})
    nom = f"catalogues/{cat.version}.json"
    stockage.ecrire_si_absent(nom, cat.octets())
    stockage.ecrire_si_version(POINTEUR, json.dumps({"catalogue": nom}).encode(), etiquette)
    return cat


def verifier(stockage: Stockage) -> list[str]:
    """Relit tout le catalogue courant et contrôle chaque objet (présent, SHA-256 juste). Liste des anomalies."""
    cat, _ = lire_courant(stockage)
    erreurs = []
    for chemin, e in sorted(cat.entrees.items()):
        try:
            if sha256(stockage.lire(cle_objet(e.sha256))) != e.sha256:
                erreurs.append(f"{chemin} : SHA-256 faux")
        except KeyError:
            erreurs.append(f"{chemin} : objet absent")
    return erreurs
