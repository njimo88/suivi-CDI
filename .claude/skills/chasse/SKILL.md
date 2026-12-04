---
name: chasse
description: Chasse du jour — lit HelloWork, Welcome to the Jungle et LinkedIn avec playwright-cli dans le Chrome déjà ouvert de Nedjmeddine, trouve 4 entreprises qui recrutent un développeur à Strasbourg, 2 offres en full remote (LinkedIn + WeLoveDevs) et 3 cibles de candidature spontanée (start-up, ESN ou agence, avec le bon contact et son email pro via ContactOut), puis remplit l'onglet « Chasse du jour » de l'app suivi CDI. À lancer chaque jour avec /chasse.
---

# /chasse — 4 offres + 2 full remote + 3 candidatures spontanées par jour

But : chaque jour, remplir l'onglet **Chasse du jour** de l'app (http://localhost:5000) avec :

- **4 offres publiées** : des entreprises qui recrutent un développeur à Strasbourg et environs (Schiltigheim, Illkirch, Lingolsheim, Entzheim…) ;
- **2 offres full remote** : des CDI de développeur en télétravail complet, partout en France ;
- **3 candidatures spontanées** : une **start-up**, une **ESN** et une **agence web/digitale** de Strasbourg et environs, sans offre publiée, avec la bonne personne à contacter (CTO, fondateur, dirigeant, responsable d'agence ou recruteur), son profil LinkedIn, son email pro si ContactOut le donne, et un message prêt à copier.

Toujours **de préférence des entreprises absentes du suivi** (le script s'en charge).

## Règles non négociables

1. **Navigateur : uniquement `playwright-cli` attaché au Chrome déjà ouvert** (là où ContactOut est installé). Jamais l'extension Claude in Chrome, jamais le navigateur intégré, jamais un nouveau navigateur Playwright. Si l'attache échoue, s'arrêter et le dire (voir étape 1), sans basculer sur un autre outil.
2. **Lecture seule.** Ne rien cliquer qui postule, sauvegarde, suit, envoie ou modifie quoi que ce soit. Pas de candidature simplifiée, pas d'invitation, pas de message, pas de « J'aime », pas de suivi. Dans le panneau ContactOut, seul le bouton qui affiche l'email est autorisé.
3. **Une seule page de résultats par recherche**, et au maximum **6 profils LinkedIn ouverts** par lancement, avec **20 à 40 secondes de pause** entre deux profils. Si une page de connexion, un captcha ou un avertissement LinkedIn apparaît : s'arrêter tout de suite et le signaler.
4. **Jamais d'envoi.** `/chasse` prépare les messages ; c'est Nedjmeddine qui les envoie lui-même (règle n° 1 du projet).
5. **Ne jamais proposer Crédit Mutuel, Euro-Information ni CIC** (même groupe). `chasse_import.py` les filtre aussi, mais ne les mets pas dans le JSON.
6. **Emails pros uniquement** : domaine de l'entreprise. Écarter gmail, hotmail, outlook, yahoo, orange, free, icloud, etc. Une adresse barrée avec un point rouge dans ContactOut est invalide.
7. Travailler dans **un onglet à soi** : le fermer à la fin et se détacher **sans fermer les onglets de Nedjmeddine**.
8. Commandes Bash : URLs entre **apostrophes simples** (le `&` casse sinon). Pas de `--%` (c'est du PowerShell).

## Étape 1 — S'attacher au Chrome ouvert

```bash
cd "$TEMP" && playwright-cli attach --cdp=chrome --session=chasse
```

- Succès : la sortie dit `Session ... attached to chrome` et liste les onglets ouverts.
- Échec (Chrome fermé ou débogage distant désactivé) : s'arrêter et dire à Nedjmeddine d'ouvrir Chrome (et, si besoin, d'autoriser le débogage distant dans `chrome://inspect/#remote-debugging`), puis de relancer `/chasse`. Ne pas utiliser un autre navigateur.
- Si la connexion tombe en cours de route (« browser is not open »), refaire l'étape 1 puis `tab-select` sur son onglet.

Ensuite, toutes les commandes utilisent `playwright-cli -s=chasse …`.

## Étape 2 — Offres publiées : lire les 3 sites

Ouvrir son propre onglet sur HelloWork (CDI, « développeur », Strasbourg, dernière semaine) :

```bash
cd "$TEMP" && playwright-cli -s=chasse tab-new 'https://www.hellowork.com/fr-fr/emploi/recherche.html?k=d%C3%A9veloppeur&l=Strasbourg+67000&c=CDI&d=w'
```

Puis lire chaque page avec le même extracteur de texte (attend 5 s que la page se charge) :

```bash
cd "$TEMP" && playwright-cli -s=chasse --raw eval "new Promise(r=>setTimeout(()=>r((document.querySelector('main')||document.body).innerText.replace(/\s+/g,' ').slice(0,6000)),5000))"
```

Les deux autres sites, dans le **même onglet** (`goto`) :

- **Welcome to the Jungle** : la recherche classique renvoie une page de présentation, il faut lire les matchs du compte (préférences déjà réglées sur Developer / Strasbourg / CDI) :
  ```bash
  cd "$TEMP" && playwright-cli -s=chasse goto 'https://www.welcometothejungle.com/fr/jobs-matches'
  ```
- **LinkedIn** (CDI, full stack, 25 km, 14 derniers jours) :
  ```bash
  cd "$TEMP" && playwright-cli -s=chasse goto 'https://www.linkedin.com/jobs/search/?keywords=d%C3%A9veloppeur%20full%20stack&location=Strasbourg%2C%20Grand%20Est%2C%20France&f_JT=F&f_TPR=r1209600&distance=25'
  ```

Pour récupérer le lien d'une offre précise (facultatif) :
```bash
cd "$TEMP" && playwright-cli -s=chasse --raw eval "JSON.stringify([...document.querySelectorAll('a')].filter(a=>/NOM_DU_POSTE/i.test(a.innerText)).slice(0,3).map(a=>a.href))"
```

Si un site affiche une page de connexion, un captcha ou rien d'exploitable : le noter, passer au site suivant, et le signaler dans le compte rendu. Ne jamais résoudre un captcha ni se connecter à la place de Nedjmeddine.

## Étape 2 bis — Offres full remote (France)

Deux sources, une seule page chacune, dans le même onglet. D'abord LinkedIn : CDI, full stack, **France**, filtre **Télétravail** (`f_WT=2`), 14 derniers jours :

```bash
cd "$TEMP" && playwright-cli -s=chasse goto 'https://www.linkedin.com/jobs/search/?keywords=d%C3%A9veloppeur%20full%20stack&location=France&f_JT=F&f_WT=2&f_TPR=r1209600'
```

Lire la page avec le même extracteur de texte. Garder seulement les offres affichées **« Télétravail »** (pas « Hybride » ni « Sur site ») et ouvertes depuis la France.

Puis **WeLoveDevs**, page dédiée aux offres dev en CDI **100 % télétravail** (salaire et expérience demandée affichés), dans le même onglet :

```bash
cd "$TEMP" && playwright-cli -s=chasse goto 'https://welovedevs.com/app/fr/emploi-teletravail'
```

Lire avec le même extracteur (attendre 6 s). Garder les offres marquées « 100% télétravail » et dont l'expérience demandée est de **3 ans ou moins** (écarter « ≥ 5 ans », « ≥ 7 ans »…). En complément, les offres marquées « Télétravail total » dans les matchs WTTJ déjà lus comptent aussi.

## Étape 3 — Candidatures spontanées : start-up, ESN, agence

Objectif : **3 cibles**, idéalement **une de chaque type** (start-up, ESN, agence web/digitale), à Strasbourg et environs, avec une personne qui décide ou recrute.

### 3a. Une page de recherche de personnes LinkedIn

Dans le **même onglet**, une seule recherche de personnes. Alterner les mots-clés d'un jour à l'autre pour ne pas retomber sur les mêmes :

| Jour | Mots-clés |
|---|---|
| lundi | `CTO start-up Strasbourg` |
| mardi | `fondateur agence web Strasbourg` |
| mercredi | `directeur agence ESN Strasbourg` |
| jeudi | `fondateur start-up Strasbourg` |
| vendredi | `talent acquisition ESN Strasbourg` |
| week-end | `gérant agence digitale Strasbourg` |

```bash
cd "$TEMP" && playwright-cli -s=chasse goto 'https://www.linkedin.com/search/results/people/?keywords=CTO%20start-up%20Strasbourg&origin=GLOBAL_SEARCH_HEADER'
cd "$TEMP" && playwright-cli -s=chasse --raw eval "new Promise(r=>setTimeout(()=>r(JSON.stringify([...document.querySelectorAll('a[href*=\"/in/\"]')].map(a=>({texte:a.closest('li')?.innerText.replace(/\s+/g,' ').slice(0,200)||a.innerText.trim().slice(0,80),url:a.href.split('?')[0]})).filter(x=>x.texte).slice(0,30))),5000))"
```

Garder les personnes dont le titre indique **CTO, fondateur, CEO, dirigeant, gérant, directeur d'agence, responsable technique, business manager ou recruteur / talent acquisition**, dans une **start-up, une ESN ou une agence web/digitale** basée à Strasbourg ou autour. Une seule personne par entreprise. Écarter les grands groupes (déjà couverts par les offres), les cabinets de recrutement qui ne recrutent pas pour eux-mêmes, et Crédit Mutuel / Euro-Information / CIC.

Si la page ne donne pas un des trois types, compléter avec **une** deuxième recherche (autre ligne du tableau), toujours une seule page.

### 3b. Profil + ContactOut, une personne à la fois

Pour chaque personne retenue (6 profils maximum au total) :

1. `goto` sur l'URL du profil, attendre 6 secondes, lire nom, titre, entreprise, ville.
2. Lire le panneau ContactOut. Son contenu n'apparaît pas dans `snapshot` (iframe d'extension) : prendre une capture (`playwright-cli -s=chasse screenshot`) et la lire. Si le panneau est fermé, cliquer l'icône ContactOut flottante à droite (par coordonnées : `mousemove x y`, `mousedown`, `mouseup`).
   - **« No contact details available » : ne rien essayer d'autre** (pas de « Find work email »), garder la personne sans email (le message passera par LinkedIn).
   - Emails masqués (`***@domaine`) : cliquer « View email » (vers x=1356, y=195 sur une capture de 1440 px de large), attendre 10 secondes, reprendre une capture.
   - Adresse barrée avec un point rouge = invalide. Point vert = valide.
3. Garder un seul email pro (règle 6), sinon laisser vide.
4. Ouvrir le site de l'entreprise (WebFetch) et retenir **une** chose concrète : un produit, un client, un secteur ou une réalisation récente. C'est le cœur du message.
5. Pause de 20 à 40 secondes avant le profil suivant.

### 3c. Le message (un par cible)

Message court, prêt à copier, que Nedjmeddine enverra lui-même par email ou sur LinkedIn :

- **80 mots maximum**, vouvoiement, commence par « Bonjour Prénom, » puis entre directement dans le sujet.
- **Pourquoi cette entreprise** d'abord (la chose concrète du site), puis une phrase : il est **développeur Full Stack, basé à Strasbourg**, et cherche un CDI ; il aimerait savoir s'ils recrutent ou recruteront bientôt, et propose un échange de 15 minutes.
- **Jamais** de stack technique (pas de PHP, .NET, React…), **jamais** « Merci d'avoir accepté ma demande de connexion », pas de reprise du CV, pas de jargon marketing, pas de tiret cadratin.
- Signature : « Nedjmeddine Djilly ».

## Étape 4 — Refermer proprement

```bash
cd "$TEMP" && playwright-cli -s=chasse tab-list
cd "$TEMP" && playwright-cli -s=chasse tab-close <index de MON onglet>
cd "$TEMP" && playwright-cli -s=chasse detach
```

Vérifier dans `tab-list` que seul l'onglet ouvert par `/chasse` est fermé.

## Étape 5 — Trier et écrire le JSON

Profil : Nedjmeddine, développeur Full Stack junior (2 ans d'alternance), stack **Node.js / Angular / React / .NET C# / Laravel / PHP / Symfony**. CDI uniquement.

**Offres** : garder celles qui collent, **classées de la plus à la moins pertinente** (10 à 15 si possible) :

- **Prioriser** : stack qui correspond, poste junior ou sans niveau précisé, publié récemment, « Soyez l'un des premiers candidats », entreprise finale (pas ESN) quand c'est possible.
- **Écarter d'office** : senior, lead, confirmé, expert, architecte, alternance, stage ; COBOL/mainframe ; postes non dev (business developer, chef de projet, commercial…) ; Crédit Mutuel / Euro-Information / CIC.

**Remote** : mêmes règles que les offres, classées de la plus à la moins pertinente (5 à 8 si possible), `localisation` = « Full remote (France) ».

**Spontanées** : toutes les cibles retenues à l'étape 3, la meilleure en premier.

Ne pas filtrer soi-même sur le suivi : le script s'en charge. Écrire le fichier dans le scratchpad de la session (UTF-8) :

```json
{
  "offres": [
    {
      "entreprise": "Nom exact de l'entreprise",
      "poste": "Intitulé du poste",
      "localisation": "Strasbourg",
      "source": "LinkedIn",
      "url": "https://... (vide si inconnu)",
      "date_publication": "2026-11-24 (vide si inconnue)",
      "raison": "Une phrase : pourquoi ça colle (stack, fraîcheur, réseau…)"
    }
  ],
  "remote": [
    {
      "entreprise": "Nom exact de l'entreprise",
      "poste": "Intitulé du poste",
      "localisation": "Full remote (France)",
      "source": "LinkedIn",
      "url": "",
      "date_publication": "2026-12-03",
      "raison": "Une phrase : pourquoi ça colle"
    }
  ],
  "spontanees": [
    {
      "entreprise": "Nom exact de l'entreprise",
      "categorie": "Start-up | ESN | Agence web",
      "localisation": "Strasbourg",
      "source": "LinkedIn + ContactOut",
      "url": "https://site-de-l-entreprise.fr",
      "contact_nom": "Prénom Nom",
      "contact_titre": "CTO",
      "contact_linkedin": "https://www.linkedin.com/in/...",
      "contact_email": "prenom.nom@entreprise.fr (vide si aucun email pro)",
      "raison": "Une phrase : ce que fait l'entreprise et pourquoi elle est intéressante",
      "message": "Bonjour Prénom,\n\n…\n\nNedjmeddine Djilly"
    }
  ]
}
```

## Étape 6 — Remplir l'onglet « Chasse du jour »

Depuis la racine du projet :

```bash
cd "/c/Users/d-nji/Desktop/suivi-CDI-repo" && PYTHONIOENCODING=utf-8 py -3 scripts/chasse_import.py "<chemin du JSON>"
```

Le script garde **4 offres**, **2 full remote** et **3 spontanées** : d'abord les entreprises **absentes du suivi**, puis seulement s'il en manque, celles déjà contactées **il y a plus de 30 jours et sans process en cours** (avec un badge « Déjà contacté le … »). Il écarte aussi ce que `/chasse` a déjà proposé depuis 30 jours, et pour les spontanées, les entreprises déjà présentes dans les onglets **ESN Strasbourg** et **Apollo**. Les spontanées avec un contact (email ou profil) passent devant.

S'il manque des offres : une deuxième recherche LinkedIn avec d'autres mots-clés (`développeur .NET`, `développeur PHP`, `développeur Angular`), une seule page, puis relancer l'import. S'il manque des spontanées : le dire dans le compte rendu, sans dépasser la limite de 6 profils.

## Étape 7 — Compte rendu

Court, en français :
- les 4 offres (poste, lieu, source, pourquoi), en signalant celles déjà dans le suivi ;
- les 2 offres full remote (poste, entreprise, source) ;
- les 3 candidatures spontanées (entreprise, type, contact, email trouvé ou non) ;
- les sites ou recherches qui n'ont rien donné, s'il y en a ;
- rappeler que tout est dans l'onglet **Chasse du jour** (http://localhost:5000) : pour les spontanées, copier le message, l'envoyer soi-même par email ou LinkedIn, puis cliquer **Envoyé par email** ou **Envoyé sur LinkedIn** (ajoute au suivi en « 1er contact » avec le canal).

Terminer par : **Tout est fait — rien d'autre à valider de ta part.**
