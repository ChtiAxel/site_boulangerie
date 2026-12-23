# Au Pain de Dunkerque

Site vitrine d'une boulangerie artisanale **fictive**, avec un espace d'administration pour le boulanger. C'est un projet de portfolio : il montre une application complète (front, API, base de données, tests, intégration continue) sur un cas concret et compréhensible.

Le site permet à un client de voir la vitrine du jour avec les prix, de savoir si la boulangerie est ouverte, de filtrer les produits par rayon, étiquette ou allergène, et de consulter la composition de chaque produit. Le boulanger, de son côté, gère le catalogue, marque un produit « épuisé aujourd'hui », règle les horaires et déclare les jours d'exception.

L'adresse (rue de l'Écluse, quartier du Jeu de Mail, Dunkerque) est fictive, comme la boulangerie.

## Aperçu

Accueil (1440 px) et sur mobile (390 px) :

![Accueil sur ordinateur](docs/screenshots/accueil-1440.png)

![Accueil sur mobile](docs/screenshots/accueil-390.png)

Catalogue et filtres :

![Catalogue](docs/screenshots/catalogue-1440.png)

Espace boulanger, liste des produits :

![Administration des produits](docs/screenshots/admin-produits-1440.png)

## Stack

- **Front** : Vue 3, Pinia, Vue Router, Vite, TypeScript. Polices auto-hébergées (Rozha One et Ysabeau Office), aucun appel externe à l'exécution.
- **API** : FastAPI, SQLAlchemy 2, Alembic, pydantic-settings.
- **Base de données** : PostgreSQL 17.
- **Outils** : Docker Compose, pytest, Vitest, Playwright, ruff, ESLint, GitHub Actions.

```text
Navigateur
    |
    v
web  (Vite, :5173) --- /api et /media (proxy) ---> api (FastAPI, :8000)
                                                      |
                                                      v
                                             db (PostgreSQL, :5432)
                                        bases : boulangerie, boulangerie_test
```

Les horaires, les jours d'exception et la règle « ouvert / fermé » sont calculés côté API, toujours en heure de Paris (`Europe/Paris`). Les prix sont stockés en centimes.

## Démarrer (Windows PowerShell, Docker Desktop)

Créer le fichier de configuration local :

```powershell
Copy-Item .env.example .env
```

Construire et lancer l'ensemble (base, API, site). Au premier démarrage, les migrations sont appliquées, le compte du boulanger est créé et les données de démonstration sont chargées :

```powershell
docker compose up --build
```

- Site : <http://localhost:5173>
- Documentation de l'API (Swagger) : <http://localhost:8000/api/docs>
- Espace boulanger : <http://localhost:5173/admin/connexion>

Connexion de démonstration : l'e-mail et le mot de passe sont ceux de `ADMIN_EMAIL` et `ADMIN_PASSWORD` dans `.env` (valeurs par défaut dans `.env.example`). À changer pour tout autre usage qu'une démonstration locale.

Remettre les données de démonstration à zéro (catalogue, horaires, photos) :

```powershell
docker compose exec api python -m app.cli reset-demo
```

Si une dépendance change dans `pyproject.toml`, `docker compose up --build` suffit. Pour `package.json`, utiliser `docker compose up --build -V` : l'option `-V` renouvelle le volume anonyme `node_modules`, qui sinon garde les anciens paquets.

Arrêter la pile :

```powershell
docker compose down
```

`docker compose down -v` supprime aussi les volumes (base et photos). Au démarrage suivant, la base `boulangerie_test` est recréée si elle manque.

## Tests

Tests de l'API (base `boulangerie_test`) :

```powershell
docker compose exec api pytest
```

Tests du front :

```powershell
docker compose run --rm web npm test -- --run
```

Tests de bout en bout (Playwright, Chromium). La pile doit tourner. Le test de l'espace boulanger lance d'abord `docker compose exec -T api python -m app.cli reset-demo` pour repartir des données de démonstration :

```powershell
cd frontend
npm ci
npx playwright install chromium
npx playwright test
```

Variables utiles : `E2E_BASE_URL` (par défaut `http://localhost:5173`) pour viser un autre site, et `E2E_RESET_CMD` pour changer la commande de remise à zéro. Attention : par défaut, la remise à zéro vise la pile de développement (`docker compose exec`, projet courant), avant et après le test de l'espace boulanger.

Pour ne pas toucher à la pile de développement, une pile isolée existe : `docker-compose.e2e.yml` (ports 5174 et 8001, volumes propres, projet `boulangerie_e2e`). Elle utilise `!override`, qui demande une version récente de Docker Compose v2.

```powershell
docker compose -p boulangerie_e2e -f docker-compose.yml -f docker-compose.e2e.yml up -d --build
```

Puis lancer les tests contre cette pile, avec sa propre remise à zéro :

```powershell
cd frontend
$env:E2E_BASE_URL = "http://localhost:5174"
$env:E2E_RESET_CMD = "docker compose -p boulangerie_e2e exec -T api python -m app.cli reset-demo"
npx playwright test
```

Supprimer la pile isolée (et ses volumes) :

```powershell
docker compose -p boulangerie_e2e -f docker-compose.yml -f docker-compose.e2e.yml down -v
```

L'intégration continue (`.github/workflows/ci.yml`) lance trois jobs : `api` (ruff, pytest), `web` (ESLint, typecheck, Vitest, build) et `e2e` (pile Compose complète puis Playwright).

## Avant un déploiement

- Limiteur de connexions : il lit l'adresse du client telle que la voit l'API. Derrière un proxy, déclarer l'adresse IP du proxy de confiance (sinon toutes les tentatives viennent d'une seule IP, ou l'IP est falsifiable).
- Mettre `COOKIE_SECURE=true` (site servi en HTTPS uniquement).
- Les sessions expirées ne sont pas purgées automatiquement : prévoir une purge périodique de la table des sessions.
- La mémoire du limiteur (en processus) n'est pas bornée : prévoir une limite ou un stockage externe si l'API est exposée à Internet.

## Photos

Les photos viennent de Wikimedia Commons, sous licences libres, et ont été adaptées (recadrage, redimensionnement). Les crédits (auteur, licence) sont affichés dans le pied de page du site et sous chaque photo de produit.
