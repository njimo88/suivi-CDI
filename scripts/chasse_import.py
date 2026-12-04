#!/usr/bin/env python3
"""
Import de la « Chasse du jour » (skill /chasse).

Reçoit la liste des offres lues par playwright-cli (classées de la plus à la moins
pertinente) et en garde 4 entreprises, une seule offre par entreprise :
  1. d'abord les entreprises absentes du suivi ;
  2. s'il en manque, des entreprises déjà contactées il y a plus de 30 jours
     et sans process en cours (affichées avec un badge « Déjà contacté le … »).

Toujours exclues :
  - Crédit Mutuel / Euro-Information / CIC (demande explicite, jamais proposées) ;
  - postes senior / lead / alternance / stage (est_exclu) ;
  - entreprises contactées il y a moins de 30 jours ou avec un process en cours ;
  - entreprises déjà proposées par /chasse dans les 30 derniers jours.

Usage :
  py -3 scripts/chasse_import.py fichier.json [--nombre 4]

Format JSON (UTF-8, BOM accepté) :
[
  {"entreprise": "Rexel France", "poste": "Développeur Fullstack React", "localisation": "Strasbourg",
   "source": "WTTJ", "url": "https://...", "date_publication": "2026-11-06",
   "raison": "React + Node, CDI, Strasbourg"}
]
"""
import argparse
import json
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lib_excel import load_candidatures
from opportunites import est_exclu, info_deja_contacte
from chasse_store import ajouter, deja_propose_recemment

# Ne jamais proposer ces entreprises (demande explicite de Nedjmeddine, 25/11/2026)
EXCLUSIONS = ("credit mutuel", "creditmutuel", "euro information", "euroinformation",
              "euro-information", "cic ")


def _norm(txt: str) -> str:
    t = unicodedata.normalize("NFKD", txt or "").encode("ascii", "ignore").decode().lower()
    return " ".join(t.replace("-", " ").split()) + " "


def est_blacklistee(entreprise: str) -> bool:
    n = _norm(entreprise)
    return any(x.replace("-", " ") in n for x in EXCLUSIONS) or n.strip() == "cic"


def selectionner(offres: list[dict], nombre: int = 4) -> tuple[list[dict], list[str]]:
    candidatures = load_candidatures()
    nouvelles, deja, rejets, vues = [], [], [], set()

    for o in offres:
        nom = (o.get("entreprise") or "").strip()
        if not nom:
            continue
        cle = _norm(nom)
        if cle in vues:
            continue
        if est_blacklistee(nom):
            rejets.append(f"{nom} — exclue (Crédit Mutuel / Euro-Information)")
            vues.add(cle)
            continue
        exclu, raison = est_exclu(o)
        if exclu:
            rejets.append(f"{nom} — {o.get('poste', '')} : {raison}")
            continue
        if deja_propose_recemment(nom):
            rejets.append(f"{nom} — déjà proposée par /chasse ces 30 derniers jours")
            vues.add(cle)
            continue
        info = info_deja_contacte(nom, candidatures)
        vues.add(cle)
        if info is None:
            nouvelles.append(o)
        elif info["cacher"]:
            rejets.append(f"{nom} — dans le suivi ({info['statut']}, {info['date']}) : trop récent ou process en cours")
        else:
            deja.append({**o, "deja_contacte": f"{info['date']} — {info['statut']}"})

    retenues = (nouvelles + deja)[:nombre]
    return retenues, rejets


def _deja_dans_autres_onglets() -> set[str]:
    """Entreprises déjà présentes dans les onglets ESN Strasbourg et Apollo (déjà des cibles spontanées)."""
    from lib_db import get_db
    noms = set()
    with get_db() as conn:
        for table, col in (("esn_strasbourg", "nom"), ("prospects_apollo", "entreprise")):
            try:
                noms |= {_norm(r[0]) for r in conn.execute(f"SELECT {col} FROM {table}").fetchall() if r[0]}
            except Exception:
                pass
    return noms


def selectionner_spontanees(cibles: list[dict], nombre: int = 3, deja_pris: set[str] = frozenset()) -> tuple[list[dict], list[str]]:
    """Candidatures spontanées (start-up / ESN / agence). Mêmes exclusions que les offres,
    plus : pas une entreprise déjà retenue aujourd'hui côté offres, ni déjà dans les onglets ESN / Apollo."""
    candidatures = load_candidatures()
    autres = _deja_dans_autres_onglets()
    nouvelles, deja, rejets, vues = [], [], [], set(deja_pris)

    for c in cibles:
        nom = (c.get("entreprise") or "").strip()
        if not nom:
            continue
        cle = _norm(nom)
        if cle in vues:
            continue
        vues.add(cle)
        if est_blacklistee(nom):
            rejets.append(f"{nom} — exclue (Crédit Mutuel / Euro-Information)")
            continue
        if cle in autres:
            rejets.append(f"{nom} — déjà dans l'onglet ESN Strasbourg ou Apollo")
            continue
        if deja_propose_recemment(nom):
            rejets.append(f"{nom} — déjà proposée par /chasse ces 30 derniers jours")
            continue
        info = info_deja_contacte(nom, candidatures)
        if info is None:
            nouvelles.append(c)
        elif info["cacher"]:
            rejets.append(f"{nom} — dans le suivi ({info['statut']}, {info['date']}) : trop récent ou process en cours")
        else:
            deja.append({**c, "deja_contacte": f"{info['date']} — {info['statut']}"})

    # Une fiche sans aucun moyen de contact ne sert à rien : on garde d'abord celles avec un contact
    def a_un_contact(x):
        return bool(x.get("contact_email") or x.get("contact_linkedin"))
    ordre = [x for x in nouvelles if a_un_contact(x)] + [x for x in deja if a_un_contact(x)] \
          + [x for x in nouvelles if not a_un_contact(x)] + [x for x in deja if not a_un_contact(x)]
    return ordre[:nombre], rejets


def _afficher(titre: str, retenues: list[dict], demandees: int, rejets: list[str], n: int):
    print(f"{titre} : {n} ajoutée(s) dans l'onglet « Chasse du jour »")
    for e in retenues:
        badge = f"  [déjà contacté {e['deja_contacte']}]" if e.get("deja_contacte") else "  [nouvelle]"
        detail = e.get("poste") or e.get("categorie") or ""
        contact = f" · contact : {e['contact_nom']}" if e.get("contact_nom") else ""
        email = f" ({e['contact_email']})" if e.get("contact_email") else ""
        lieu = ", ".join(x for x in (e.get("localisation"), e.get("source")) if x)
        print(f"  + {e['entreprise']} — {detail}{f' ({lieu})' if lieu else ''}{contact}{email}{badge}")
    if len(retenues) < demandees:
        print(f"  ! Seulement {len(retenues)} retenue(s) sur {demandees} demandées")
    if rejets:
        print("  Écartées :")
        for r in rejets:
            print(f"    - {r}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("fichier")
    parser.add_argument("--nombre", type=int, default=4, help="offres publiées à garder")
    parser.add_argument("--spontanees", type=int, default=3, help="candidatures spontanées à garder")
    parser.add_argument("--remote", type=int, default=2, help="offres full remote à garder")
    args = parser.parse_args()

    with open(args.fichier, encoding="utf-8-sig") as f:
        data = json.load(f)
    # Ancien format : une simple liste d'offres
    offres = data if isinstance(data, list) else data.get("offres", [])
    spontanees = [] if isinstance(data, list) else data.get("spontanees", [])
    remote = [] if isinstance(data, list) else data.get("remote", [])

    retenues, rejets = selectionner(offres, args.nombre)
    n = ajouter(retenues, "offre")
    _afficher("Offres publiées", retenues, args.nombre, rejets, n)
    pris = {_norm(e["entreprise"]) for e in retenues}

    if remote or not isinstance(data, list):
        # Full remote (France) : mêmes règles que les offres, sans reprendre une entreprise déjà retenue
        ret_rm, rej_rm = selectionner([o for o in remote if _norm(o.get("entreprise") or "") not in pris], args.remote)
        n_rm = ajouter(ret_rm, "remote")
        print()
        _afficher("Offres full remote", ret_rm, args.remote, rej_rm, n_rm)
        pris |= {_norm(e["entreprise"]) for e in ret_rm}

    if spontanees or not isinstance(data, list):
        ret_sp, rej_sp = selectionner_spontanees(spontanees, args.spontanees, pris)
        n_sp = ajouter(ret_sp, "spontanee")
        print()
        _afficher("Candidatures spontanées", ret_sp, args.spontanees, rej_sp, n_sp)


if __name__ == "__main__":
    main()
