# Au Pain de Dunkerque — document de conception

Date : 2026-12-18
Repo : `ChtiAxel/site_boulangerie`

## 1. Intention

Site d'une boulangerie artisanale **fictive**, « Au Pain de Dunkerque », construit comme
**projet de CV**. Il doit démontrer deux choses à un recruteur :

1. un **front-end très soigné**, avec une direction artistique qui ne ressemble pas aux
   sites habituels ni aux gabarits générés par IA ;
2. un **full-stack sérieux** : API, base de données, authentification, tests, Docker.

Côté « client fictif », le but du site est de **donner envie de passer en boutique** :
montrer les produits (prix, descriptions, allergènes…), ce qui est disponible aujourd'hui,
et si la boutique est ouverte en ce moment. Pas de commande ni de paiement en ligne.

## 2. Objectifs, non-objectifs, anti-objectifs

**Objectifs**
- Catalogue public des produits, par catégorie, filtrable.
- Indicateur « Ouvert / Fermé » calculé à partir des horaires.
- Espace boulanger protégé pour gérer produits, disponibilités et horaires sans toucher au code.
- Projet lançable en local avec une seule commande Docker, données de démo incluses.
- Code testé, typé, lisible par un recruteur.

**Non-objectifs (pour l'instant)**
- Commande, réservation, panier, paiement.
- Plusieurs comptes ou rôles (un seul compte boulanger).
- Mise en ligne publique (le projet reste local, mais doit rester déployable plus tard).
- Multilingue (français uniquement).
- Formulaire de contact, newsletter, avis clients.

**Anti-objectifs (ce qui ferait échouer le projet même s'il « marche »)**
- Un site qui ressemble à un template : grille de cartes générique, Inter/Playfair/Cormorant,
  dégradés violets, sections qui apparaissent en fondu au scroll.
- Des faux avis, faux chiffres ou faux témoignages.
- Un espace admin contournable (API d'écriture accessible sans authentification).
- Une page lente ou cassée sur mobile.

## 3. Contraintes

- Stack choisie : **Vue 3 + TypeScript + Vite** (front), **FastAPI (Python)** (API),
  **PostgreSQL** (base). Tout orchestré par **Docker Compose**.
- Le développeur connaît déjà Vue 3/TS/Vite (projet `portfolio`) et Python/Docker/pytest
  (projet `appli_intelligente`) : rester dans ces outils.
- Environnement de dev : Windows 11 + Docker Desktop. Les commandes du README doivent marcher
  sous PowerShell (pas de `make` obligatoire).
- Configuration exclusivement par variables d'environnement (`.env`, avec `.env.example`
  commité), pour permettre une mise en ligne ultérieure sans refonte.
- Photos : **libres de droits** (Unsplash licence, Wikimedia CC0/CC BY), crédits listés.

## 4. Approches envisagées

| Approche | Pour | Contre |
|---|---|---|
| **1. Vue 3 SPA + API FastAPI + PostgreSQL** *(retenue)* | Réutilise Vue/TS et Python ; séparation front/back très lisible « full-stack » ; Swagger auto-généré à montrer | Deux applis à faire tenir ensemble ; SEO moindre (sans importance en local) |
| 2. Nuxt (SSR) + PostgreSQL | Un seul projet TS, pages rapides et bien référencées | Nouveau framework ; frontière front/back moins visible |
| 3. Vue 3 + Spring Boot / NestJS + PostgreSQL | Très reconnu en entreprise / ESN | Beaucoup plus lourd ; back à réapprendre de zéro |

**Choix : approche 1**, retenue par le porteur du projet. PostgreSQL plutôt que MySQL
(proposition acceptée) : plus valorisé et ajoute une compétence au CV.

## 5. Ce qui a été décidé

### 5.1 Identité et direction artistique — « La Devanture »

Base Belle Époque parisienne, interprétée comme **la vitrine peinte de la boutique**.

- **Palette** : vert bouteille `#14342a` (fond principal), or `#c9a44c` (lettrage, filets,
  boutons), crème `#efe4c8` (étiquettes, texte sur vert). Accent « disponible » vert clair
  `#7fc28a`. Pas de violet.
- **Typographies** : *Rozha One* (titres, prix, lettrage) + *Ysabeau Office* (texte, UI).
  Auto-hébergées (pas d'appel Google Fonts à l'exécution).
- **Héros de l'accueil** : photo plein cadre assombrie, encadrée d'un **double filet doré** ;
  le nom « AU PAIN DE DUNKERQUE » en **lettres dorées cintrées** (SVG `textPath`), comme peint
  sur la vitre ; sous-titre « BOULANGERIE · PÂTISSERIE » ; bouton « Voir la vitrine du jour ».
- **Produits = étiquettes-prix de vitrine** : petites étiquettes crème à coins coupés et
  œillet, gros chiffre du prix (euros en grand, centimes en petit), nom dessous. Produit
  épuisé : étiquette atténuée et prix barré.
- **Indicateur d'ouverture** dans la barre du haut : pastille + « Ouvert — ferme à 19h30 » /
  « Fermé — ouvre demain à 7h00 ».
- **Mouvement** : entrée du héros une fois au chargement ; micro-interactions au survol
  (étiquette qui se soulève de 2 px, photo qui zoome légèrement dans son cadre, boutons
  qui réagissent au clic). Pas d'apparition en fondu au scroll, pas de parallaxe.
  `prefers-reduced-motion` respecté.
- Maquette de référence : `.superpowers/brainstorm/…/content/da-belle-epoque-v2.html`
  (direction A), non versionnée — les captures utiles sont reprises dans le plan.

### 5.2 Pages publiques

| Page | Contenu |
|---|---|
| **Accueil** `/` | Héros devanture ; « La vitrine du jour » (produits publiés et mis en vitrine ; les épuisés y restent, atténués et prix barré) ; horaires du jour + indicateur ouvert/fermé ; accès rapides aux catégories |
| **Nos produits** `/produits` | Catalogue groupé par catégorie ; filtres par étiquette (Nouveau, De saison, Bio…) et **« sans tel allergène »** ; filtres reflétés dans l'URL |
| **Fiche produit** `/produits/:slug` | Photo, nom, prix, poids/portion, description, ingrédients, allergènes, étiquettes, disponibilité du jour |
| **La Maison** `/la-maison` | Histoire (fictive, assumée) de la boulangerie, savoir-faire |
| **Infos pratiques** `/infos` | Horaires de la semaine, fermetures et horaires spéciaux à venir, adresse (rue et quartier), plan |

Pied de page : crédits photos sur une ligne, lien vers l'espace boulanger discret.
Le site est **responsive**, conçu d'abord pour mobile.

### 5.3 Fiche produit (données)

- nom, slug (URL), description, **prix** (stocké en centimes), **poids ou portion** (texte
  libre : « 400 g », « pour 6 personnes »), **ingrédients** (texte), **catégorie** (une),
  **étiquettes** (plusieurs), **allergènes** (parmi les **14 allergènes réglementaires UE**),
  photo, **mise en vitrine** (oui/non), **épuisé aujourd'hui** (oui/non), **publié** (oui/non),
  ordre d'affichage.

### 5.4 Espace boulanger `/admin`

- **Un seul compte**, créé au premier démarrage depuis les variables d'environnement
  (`ADMIN_EMAIL`, `ADMIN_PASSWORD`).
- Connexion par e-mail + mot de passe.
- Gère : produits (créer, modifier, supprimer, réordonner, publier/dépublier, envoyer ou
  remplacer la photo), mise en vitrine, **épuisé du jour** (bascule rapide depuis la liste),
  catégories, étiquettes, horaires hebdomadaires, exceptions (fermetures et horaires spéciaux).
- Les 14 allergènes sont une liste fixe (non modifiable).

### 5.5 Horaires et ouvert/fermé

- Horaires hebdomadaires avec **jusqu'à deux plages par jour** (ex. 7h–13h et 15h30–19h30),
  jour entièrement fermé possible.
- **Exceptions au planning** (décidé par le porteur du projet : jours entiers **et** horaires
  spéciaux) : une période (date de début, date de fin) + un motif affiché, et **soit**
  « fermé toute la journée », **soit** des plages horaires spéciales (jusqu'à deux par jour,
  comme le planning normal) qui remplacent l'horaire habituel sur ces dates. Exemples :
  « Congés d'été, fermé du 1er au 15 août » ; « Réveillon, 24 décembre 7h–16h » ;
  « 1er mai, ouvert 7h–12h30 » (un jour normalement fermé peut donc ouvrir).
  Une exception prime toujours sur le planning hebdomadaire ; deux exceptions ne peuvent pas se
  chevaucher (refusé à l'enregistrement).
- Les pages publiques affichent les exceptions à venir (Infos pratiques) et, sur l'accueil,
  l'horaire **réel** du jour (exception comprise).
- Statut ouvert/fermé calculé **côté serveur** en fuseau `Europe/Paris`, exposé par l'API
  (statut, heure de prochaine fermeture ou de prochaine ouverture). Le front le rafraîchit
  périodiquement (≈ toutes les minutes).

### 5.6 Photos

- Données de démo : une vingtaine de produits avec photos libres de droits ; crédits stockés
  avec la photo et affichés en pied de page.
- Photos envoyées par le boulanger : stockées sur un volume Docker, servies par l'API.

### 5.7 Exécution

- `docker compose up` lance PostgreSQL, l'API et le front ; migrations et données de démo
  appliquées automatiquement au premier démarrage.
- Local uniquement pour l'instant ; rien qui empêche une mise en ligne plus tard.

## 6. Propositions du concepteur (à valider en relisant)

Ces choix n'ont pas été demandés explicitement ; ils sont pris par défaut et peuvent être
contestés :

1. **« Épuisé » se réinitialise tout seul le lendemain** : on stocke la date à laquelle le
   produit a été marqué épuisé ; il n'est épuisé que si cette date est aujourd'hui. Le
   boulanger n'a pas à tout remettre à zéro chaque matin.
2. **Vitrine du jour** = produits publiés et marqués « en vitrine », **y compris les épuisés**,
   qui restent visibles, étiquette atténuée et prix barré (effet vitrine réelle), placés après
   les disponibles.
3. **Authentification** : jeton de session dans un **cookie httpOnly, SameSite=Strict**
   (pas de jeton dans le `localStorage`), mot de passe haché en **argon2**, limitation des
   tentatives de connexion.
4. **Côté API** : FastAPI + SQLAlchemy 2 + Alembic (migrations) + Pydantic v2 ; documentation
   Swagger sur `/docs`.
5. **Côté front** : Vue 3 + Vue Router + Pinia, CSS écrit à la main avec des variables
   (pas de Tailwind ni de librairie de composants : la DA doit rester unique).
6. **Photos envoyées** : JPEG/PNG/WebP, 5 Mo max, redimensionnées en WebP (plusieurs tailles)
   avec Pillow.
7. **Qualité** : pytest (API), Vitest (logique front, dont le calcul d'affichage des horaires),
   Playwright (quelques parcours : consulter un produit, filtrer par allergène, se connecter
   et marquer un produit épuisé) ; ruff, ESLint, Prettier, `vue-tsc` ; **GitHub Actions** qui
   lance lint + tests à chaque push.
8. **Structure du repo** : `backend/`, `frontend/`, `docker-compose.yml`, `.env.example`,
   `README.md` (captures, lancement, architecture).
9. **Adresse fictive** : rue et quartier seulement, pas de numéro ni de vrai téléphone ;
   e-mails en `.example`.
10. **Plan sur `/infos`** : une **carte dessinée en SVG dans la DA** (quartier stylisé, filets
    dorés, la boutique marquée), sans aucun appel externe ni fausse adresse pointée sur une
    vraie carte.
11. **Maquettes des autres pages avant de les coder** : seule la page d'accueil est maquettée.
    La première étape du plan produit des maquettes HTML de *Nos produits*, *Fiche produit*,
    *La Maison*, *Infos* et de l'*espace boulanger*, validées par le porteur du projet avant
    l'implémentation de ces écrans. Le catalogue reste dans le langage « étiquettes de
    vitrine », jamais une grille de cartes générique.
12. **Espace boulanger** : même palette et mêmes typos que le site, mais une mise en page
    **sobre et fonctionnelle** (listes, formulaires), sans le décor de devanture.
13. **Données de démo et compte admin** : les données de démo ne sont chargées que si la base
    est vide ; une commande `reset-demo` (documentée dans le README) remet la base à l'état de
    démo. Au démarrage, le compte admin est créé s'il n'existe pas, et son mot de passe est
    **resynchronisé** depuis `ADMIN_PASSWORD` (projet local : `.env` fait foi).

## 7. Laissé au constructeur

- Le découpage exact des composants Vue et des modules Python.
- Le schéma SQL détaillé (tables, index) tant qu'il respecte les données décrites.
- Le contenu rédactionnel (textes de La Maison, descriptions des produits) dans le ton de la
  DA, sans faux avis ni faux chiffres.
- Le choix précis des photos libres de droits, et la rue/quartier fictifs.
- Le format des réponses d'API et les codes d'erreur, tant qu'ils restent cohérents et
  documentés dans Swagger.
