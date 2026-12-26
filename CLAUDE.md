# Guide-peche

Relevé horaire des débits de la Sambre et de la Meuse, estimation à 14 jours, alertes ntfy et notes du week-end
pour la pêche de Clément. Python 3.11, données en CSV dans le dépôt, tout tourne par GitHub Actions.
Le `README.md` décrit chaque script ; ce fichier dit ce qu'il faut savoir avant de modifier.

Le site et les vues 3D n'en font plus partie : ne pas les chercher ni les recréer ici.

## Répondre à Clément

Français, vouvoiement, réponse d'abord, franc et court, sans jargon.

## Commandes

```
pip install -r requirements.txt
python -m py_compile *.py                                # contrôle minimal : il n'y a pas de tests
python collecte.py --lat 50.355 --lon 4.32               # lecture seule, écrit sur la sortie standard
python weekend.py 2027-01-02                             # réécrit data/weekend.md
python debits.py run                                     # modifie data/ et state.json
```

- Sans la variable `NTFY_TOPIC`, aucune notification ne part : ne pas la définir pour un essai.
- Après un essai local, annuler les changements de `data/` et `state.json` avant de committer.
- Accès réseau nécessaires : `hydrometrie.wallonie.be` (SPW) et les hôtes `*.open-meteo.com`.

## Qui dépend de quoi

- `debits.py` est la base : `weekend.py`, `collecte.py`, `rejeu.py` et `retex.py` l'importent, et il appelle
  `opportunites.py`. Une règle n'a qu'une définition : la réutiliser, ne pas la recopier.
- Le skill « conditions-peche » lance `collecte.py`. Changer ses options ou sa sortie peut le casser.
- La tâche Claude « Bulletin week-end pêche » (mercredi 19 h 36) lit `data/weekend.md` : garder ce chemin et la
  ligne « Calculé le ».
- Les noms de colonnes des CSV servent aux scripts et aux lecteurs extérieurs : ne pas les renommer.

## Workflows

| Fichier | Déclenchement |
|---|---|
| `debits.yml` | chaque heure par cron-job.org (`workflow_dispatch`), avec le cron GitHub en secours |
| `weekend.yml` | mercredi, cron GitHub seul |
| `retex.yml` | ouverture d'un ticket « Retex » par un des deux comptes de Clément |
| `rejeu.yml` | à la main seulement |

Le cron de GitHub prend souvent des heures de retard : ne rien faire dépendre de son heure exacte.

## À ne pas toucher sans l'accord de Clément

- `state.json` : mémoire des alertes. Le modifier peut renvoyer ou bloquer des alertes.
- Les seuils : `config/seuils.json` et `CONFLUENCE` dans `opportunites.py`.
- `notifications` dans `config/seuils.json` : crue, décrue, point et confluence sont coupées exprès depuis le
  17/12/2026 (le widget « Rivières » les remplace). Seul « congé » reste actif.
- Le contrôle des auteurs dans `retex.yml` : le dépôt est public, il empêche un inconnu d'écrire des données.

## Git

- Le robot `guide-peche-bot` committe sur `main` presque chaque heure : faire `git pull --rebase` avant de pousser,
  et ne jamais forcer un envoi sur `main`.
- Le dépôt est public. N'y mettre ni secret (le canal ntfy est dans le secret `NTFY_TOPIC`) ni donnée personnelle.
