# Au Pain de Dunkerque — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the showcase site of the fictional artisan bakery « Au Pain de Dunkerque »: a public Vue site (catalogue, today's showcase, open/closed status) and a single-account baker back-office, backed by a FastAPI + PostgreSQL API, all started locally with `docker compose up`.

**Architecture:** Two apps in one repo. `backend/` is a FastAPI REST API under `/api` (SQLAlchemy 2 + Alembic on PostgreSQL, uploaded photos on a Docker volume served under `/media`). `frontend/` is a Vue 3 SPA; in development the Vite server proxies `/api` and `/media` to the API so the session cookie is same-origin. Business rules (open/closed, sold-out of the day) are computed server-side in `Europe/Paris`.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic v2 + pydantic-settings, psycopg 3, pwdlib[argon2], Pillow, pytest + httpx; Node 22, Vue 3, TypeScript, Vite, Vue Router, Pinia, Vitest + @vue/test-utils, Playwright; PostgreSQL 17; Docker Compose; ruff, ESLint, Prettier, vue-tsc; GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-18-site-boulangerie-design.md` — read it before any task. Section numbers below (§5.1 …) refer to it.

## Global Constraints

- All user-facing text in **French**. Code identifiers, comments and commit messages may be English; commit messages follow Conventional Commits.
- Timezone for every business rule: `Europe/Paris` (`zoneinfo.ZoneInfo("Europe/Paris")`). Never use the container's local time or UTC dates for "today".
- Prices stored as integer **cents** (`price_cents > 0`), displayed `1,30 €` (fr-FR).
- Palette (§5.1): green `#14342a`, gold `#c9a44c`, cream `#efe4c8`, available `#7fc28a`. **No violet** anywhere.
- Fonts: **Rozha One** (headings, prices, lettering) + **Ysabeau Office** (text, UI), self-hosted via `@fontsource/rozha-one` and `@fontsource/ysabeau-office`. No Google Fonts request at runtime. Never Inter, Playfair, Cormorant, Fraunces, DM Serif.
- No external network call at runtime from the site (fonts, map, analytics).
- No fade-in on scroll, no parallax; hero entrance once on load; hover micro-interactions (price tag lifts 2px, photo zooms ≤ 1.03 in its frame, buttons press); `prefers-reduced-motion: reduce` disables all of it.
- Fictional address: street and district only, no house number, no real phone format, e-mails on `.example`. No fake reviews, quotes or figures.
- All configuration via environment variables; `.env.example` committed, `.env` git-ignored. Variables: `DATABASE_URL`, `TEST_DATABASE_URL`, `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `SESSION_DAYS` (default 7), `MEDIA_DIR` (default `/data/media`), `COOKIE_SECURE` (default `false`).
- Responsive, mobile first: every public page checked at 1440, 768 and 390 px; nothing overflows at 320 px; tap targets ≥ 44 px.
- Accessibility: one `h1` per page, alt on every photo, visible focus ring, keyboard-usable admin.
- Commands in the README must work in Windows PowerShell with Docker Desktop (no `make` required).
- API: every route under `/api`; Swagger at `/api/docs`; errors as `{"detail": "<message en français>"}`.

## Review Focus

1. **"Today" at night**: at 00:30 Paris (23:30 UTC the day before), a product marked sold-out yesterday must show as available, and the status must use the Paris date. → tests in Task 3 and Task 6.
2. **Open/closed around edges**: exactly at an opening or closing minute, during a DST change day, on a weekday with no slots, and when an exception (closed or special hours) covers today → tests in Task 3.
3. **Bad uploads**: a text file renamed `.jpg`, a 6 MB image, a GIF → 415/413 with a French message, never 500, and the previous photo is kept. → tests in Task 8.
4. **Admin without a valid session**: no cookie, an expired session, a logged-out token → 401 on every `/api/admin/*` route; a 6th failed login within 15 minutes → 429. → tests in Task 4 (parametrised over all admin routes).
5. **Integrity conflicts**: deleting a category that still has products → 409; overlapping exceptions → 409; more than two slots on a day or `opens >= closes` → 422; unknown filter value (`?without=foo`) → 422. → tests in Tasks 5, 6, 7.

---

## File Structure

```
.env.example · .gitignore · docker-compose.yml · README.md
.github/workflows/ci.yml
docker/postgres-init.sql                 # creates boulangerie_test
backend/
  Dockerfile · pyproject.toml · alembic.ini · entrypoint.sh
  alembic/env.py · alembic/versions/0001_initial.py
  app/main.py                            # create_app(): routers, /media static, /api/health
  app/config.py                          # Settings (pydantic-settings)
  app/db.py                              # engine, SessionLocal, Base, get_db
  app/timeutil.py                        # PARIS, now_paris(), today_paris()
  app/auth/{models,security,ratelimit,deps,router}.py
  app/hours/{models,schemas,status,service,router_public,router_admin}.py
  app/catalog/{models,schemas,service,router_public,router_admin}.py
  app/media/storage.py · app/media/router_admin.py
  app/seed/{data.py,photos/,run.py}
  app/cli.py                             # python -m app.cli ensure-admin|seed|reset-demo
  tests/conftest.py · tests/test_*.py
frontend/
  Dockerfile · package.json · vite.config.ts · vitest.config.ts · playwright.config.ts
  index.html · src/main.ts · src/App.vue · src/router.ts
  src/api/{client,types}.ts
  src/lib/{format,status,filters}.ts     # pure, unit-tested
  src/styles/{tokens,base}.css
  src/components/{SiteHeader,SiteFooter,OpenStatus,DevantureHero,PriceTag,ProductPhoto,AllergenBadges,HoursTable,QuarterMap}.vue
  src/views/{HomeView,ProductsView,ProductView,MaisonView,InfosView,NotFoundView}.vue
  src/admin/{AdminLayout,LoginView,ProductsAdmin,ProductForm,CategoriesTagsAdmin,HoursAdmin,ExceptionsAdmin}.vue
  src/stores/auth.ts
  src/**/*.spec.ts · e2e/*.spec.ts
design/mockups/*.html                    # Task 10, validated by the project owner
```

---

### Task 1: Backend skeleton, database and Compose

**Files:**
- Create: `.gitignore` (append `.env`, `__pycache__/`, `node_modules/`, `dist/`, `/media/`, `test-results/`), `.env.example`, `docker-compose.yml`, `docker/postgres-init.sql`, `backend/Dockerfile`, `backend/pyproject.toml`, `backend/app/{__init__,main,config,db,timeutil}.py`, `backend/tests/conftest.py`
- Test: `backend/tests/test_health.py`

**Interfaces:**
- Produces: `create_app() -> FastAPI`; `Settings` with the env vars of Global Constraints; `get_db() -> Iterator[Session]`; `Base` (DeclarativeBase); `PARIS: ZoneInfo`; `now_paris() -> datetime` (aware); `today_paris() -> date`. Fixtures `client` (TestClient) and `db` (Session) in `conftest.py`, DB truncated between tests (all tables except `allergens`).
- Compose services: `db` (postgres:17, volume `pgdata`, init script), `api` (port 8000, volume `media:/data/media`, depends_on db healthy).

- [ ] **Step 1: Write the failing test** `test_health_returns_ok`: `client.get("/api/health")` → 200, `{"status": "ok"}`.
- [ ] **Step 2: Run it** — `docker compose run --rm api pytest tests/test_health.py -v` → FAIL (route missing).
- [ ] **Step 3: Implement** settings, db, timeutil, `create_app()` with `/api/health`, Swagger at `/api/docs` (`docs_url="/api/docs"`, `openapi_url="/api/openapi.json"`). Tests read `TEST_DATABASE_URL` (no tables yet; Task 2 adds `alembic upgrade head` once per session to `conftest.py`).
- [ ] **Step 4: Run** the test and `docker compose run --rm api ruff check .` → PASS, no lint errors.
- [ ] **Step 5: Commit** — `feat(api): initialiser FastAPI, PostgreSQL et Docker Compose`

### Task 2: Data model and initial migration

**Files:**
- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial.py`, `backend/app/auth/models.py`, `backend/app/hours/models.py`, `backend/app/catalog/models.py`
- Test: `backend/tests/test_models.py`

**Interfaces — tables (produced for every later task):**
- `categories(id, name, slug UNIQUE, position int)`
- `tags(id, name, slug UNIQUE)`
- `allergens(code PK varchar, name, position)` — filled **by the migration** with the 14 EU allergens, in this order: `gluten` Gluten · `crustaces` Crustacés · `oeufs` Œufs · `poissons` Poissons · `arachides` Arachides · `soja` Soja · `lait` Lait · `fruits_a_coque` Fruits à coque · `celeri` Céleri · `moutarde` Moutarde · `sesame` Sésame · `sulfites` Sulfites · `lupin` Lupin · `mollusques` Mollusques
- `products(id, name, slug UNIQUE, description text, price_cents int CHECK >0, portion varchar(60), ingredients text, category_id FK RESTRICT, photo_key varchar NULL, photo_credit varchar NULL, featured bool, published bool, sold_out_on date NULL, position int, created_at, updated_at)`
- `product_tags(product_id, tag_id)`, `product_allergens(product_id, allergen_code)` — cascade on product delete
- `weekly_slots(id, weekday smallint 0=lundi…6=dimanche, opens time, closes time)`
- `schedule_exceptions(id, start_date, end_date, label varchar(80), closed bool)`, `exception_slots(id, exception_id FK CASCADE, opens, closes)`
- `admin_users(id, email UNIQUE, password_hash)`, `admin_sessions(id, token_hash UNIQUE, user_id FK CASCADE, expires_at timestamptz)`
- ORM classes: `Category, Tag, Allergen, Product, WeeklySlot, ScheduleException, ExceptionSlot, AdminUser, AdminSession`.

- [ ] **Step 1: Write failing tests**: `test_migration_creates_14_allergens` (count 14, first `gluten`, last `mollusques`); `test_price_must_be_positive` (insert product with `price_cents=0` → `IntegrityError`); `test_category_with_products_cannot_be_deleted` (→ `IntegrityError`).
- [ ] **Step 2: Run** `pytest tests/test_models.py -v` → FAIL.
- [ ] **Step 3: Implement** models and `0001_initial.py`; switch `conftest.py` to `alembic upgrade head`.
- [ ] **Step 4: Run** → PASS; `alembic downgrade base && alembic upgrade head` succeeds on the test DB.
- [ ] **Step 5: Commit** — `feat(api): modèle de données et migration initiale`

### Task 3: Opening status computation (pure)

**Files:**
- Create: `backend/app/hours/status.py`
- Test: `backend/tests/test_status.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) Slot(opens: time, closes: time)`
  - `@dataclass(frozen=True) Exception_(start: date, end: date, label: str, closed: bool, slots: tuple[Slot, ...])`
  - `slots_for_day(day: date, weekly: Mapping[int, Sequence[Slot]], exceptions: Sequence[Exception_]) -> tuple[tuple[Slot, ...], str | None]` — the exception covering `day` wins (closed → `()`), else weekly slots for `day.weekday()`; second value is the exception label or `None`.
  - `@dataclass(frozen=True) Status(is_open: bool, closes_at: datetime | None, next_opening: datetime | None, today_slots: tuple[Slot, ...], today_label: str | None)`
  - `compute_status(now: datetime, weekly, exceptions, horizon_days: int = 60) -> Status` — `now` is aware Paris time; a slot is open on `opens <= now.time() < closes`; `closes_at` is that slot's close (aware, Paris); `next_opening` is the first slot start strictly after `now` searching today then the next `horizon_days` days, else `None`. Datetimes built with `datetime.combine(day, t, tzinfo=PARIS)`.

- [ ] **Step 1: Write failing tests** (weekly fixture: Tue–Sat `07:00–13:00` + `15:30–19:30`, Sun `07:00–12:30`, Mon closed):
  - `test_open_in_morning_slot`: Tue 2026-12-15 10:00 → open, `closes_at` 13:00 same day.
  - `test_closed_at_lunch_next_opening_same_day`: Tue 14:00 → closed, `next_opening` Tue 15:30.
  - `test_closing_minute_is_closed`: Tue 19:30 → closed, `next_opening` Wed 07:00.
  - `test_opening_minute_is_open`: Tue 07:00 → open.
  - `test_monday_closed_next_is_tuesday`: Sun 13:00 → `next_opening` Tue 07:00.
  - `test_exception_closed_skips_days`: exception 2027-08-01→2027-08-15 closed → on 2027-08-03 10:00 closed, `today_label` "Congés d'été", `next_opening` 2027-08-17 07:00 (16th is a Monday).
  - `test_exception_special_hours_replace_weekly`: 2026-12-24 `07:00–16:00` "Réveillon" → 17:00 closed, 15:00 open with `closes_at` 16:00, `today_slots` = the special slot.
  - `test_exception_opens_a_normally_closed_day`: exception on Monday 2027-05-03, `07:00–12:30` "Pont de mai" → open at 08:00.
  - `test_dst_day`: Sun 2027-03-28 (DST starts) 10:00 → open, `closes_at.utcoffset()` = +2h.
  - `test_no_slots_at_all_gives_no_next_opening`: empty weekly → `next_opening is None`.
- [ ] **Step 2: Run** `pytest tests/test_status.py -v` → FAIL (module missing).
- [ ] **Step 3: Implement** `status.py` (no DB access).
- [ ] **Step 4: Run** → all PASS.
- [ ] **Step 5: Commit** — `feat(api): calcul ouvert/fermé avec exceptions`

### Task 4: Admin authentication

**Files:**
- Create: `backend/app/auth/{security,ratelimit,deps,router}.py`, `backend/app/cli.py` (command `ensure-admin` only for now)
- Test: `backend/tests/test_auth.py`, `backend/tests/test_admin_routes_protected.py`

**Interfaces:**
- Produces: `hash_password(p: str) -> str`, `verify_password(p: str, h: str) -> bool` (pwdlib argon2); `ensure_admin(db, email: str, password: str) -> AdminUser` (create if missing, **re-hash and update password if it differs** — spec §6.13); dependency `require_admin(request, db) -> AdminUser` raising 401 `"Authentification requise"`; `LoginRateLimiter(max_failures=5, window=timedelta(minutes=15))` keyed by `(client_ip, email.lower())`, in memory.
- Routes: `POST /api/auth/login {email, password}` → 204 + cookie `session` (random `secrets.token_urlsafe(32)`, only its SHA-256 stored, `HttpOnly`, `SameSite=Strict`, `Path=/`, `Secure` from `COOKIE_SECURE`, max-age `SESSION_DAYS`); wrong credentials → 401 `"Identifiants incorrects"`; limited → 429 `"Trop de tentatives, réessayez dans 15 minutes"`. `POST /api/auth/logout` → 204, deletes the session row and cookie. `GET /api/auth/me` → `{"email": ...}` or 401.
- Every router under `/api/admin` is mounted with `dependencies=[Depends(require_admin)]`.

- [ ] **Step 1: Write failing tests**: login OK sets an HttpOnly SameSite=Strict cookie and `/me` returns the email; wrong password → 401; 6th failure → 429 even with the right password; logout then `/me` → 401; expired session (`expires_at` in the past) → 401; `ensure_admin` called twice with a new password → login works with the new one only. In `test_admin_routes_protected.py`, iterate `app.routes` whose path starts with `/api/admin` and assert 401 without cookie (test grows automatically with later tasks).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(api): authentification du compte boulanger`

### Task 5: Hours API

**Files:**
- Create: `backend/app/hours/{schemas,service,router_public,router_admin}.py`
- Test: `backend/tests/test_hours_api.py`

**Interfaces:**
- Consumes: `compute_status`, `slots_for_day`, `now_paris` (Task 3, 1), `require_admin` (Task 4).
- Produces (JSON, times `"HH:MM"`, datetimes ISO 8601 with offset):
  - `GET /api/status` → `{is_open, closes_at, next_opening, today: {date, slots: [{opens, closes}], label}}`
  - `GET /api/hours` → `{weekly: [{weekday, slots}] (7 entries, 0=lundi), exceptions: [{id, start_date, end_date, label, closed, slots}]}` — exceptions whose `end_date >= today`, sorted by `start_date`.
  - `PUT /api/admin/hours/weekly` body = same `weekly` array (full replace) → 200 returns it.
  - `GET|POST /api/admin/exceptions`, `PUT|DELETE /api/admin/exceptions/{id}`.
  - Validation → 422: more than 2 slots a day; `opens >= closes`; two slots of a day overlapping; `closed=true` with slots; `closed=false` without slots; `end_date < start_date`; label empty or > 80 chars. Overlap with another exception → 409 `"Cette période chevauche une exception existante"`.
- `now_paris` is injected via a FastAPI dependency `get_now` so tests override it.

- [ ] **Step 1: Write failing tests** for each response shape, each 422 case, the 409 overlap, and `/api/status` with `get_now` overridden to Tue 10:00 → `is_open: true`, `closes_at` ends with `13:00:00+01:00`.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(api): horaires, exceptions et statut d'ouverture`

### Task 6: Public catalogue API

**Files:**
- Create: `backend/app/catalog/{schemas,service,router_public}.py`
- Test: `backend/tests/test_catalog_public.py`

**Interfaces:**
- Consumes: models (Task 2), `today_paris` via dependency `get_today` (overridable).
- Produces:
  - `ProductSummary {id, slug, name, price_cents, portion, category: {slug, name}, tags: [{slug, name}], allergens: [{code, name}], photo: Photo | null, featured, sold_out: bool}` with `Photo {s480, s960, s1600, credit}` (URLs `/media/products/<key>-<w>.webp`).
  - `ProductDetail` = summary + `description, ingredients`.
  - `sold_out = (sold_out_on == today_paris())`.
  - `GET /api/categories` (by `position`), `GET /api/tags` (by name), `GET /api/allergens` (by `position`).
  - `GET /api/products?category=<slug>&tag=<slug>&tag=…&without=<code>&without=…` → published products only, ordered by category position then product position; multiple `tag` = **all** required; `without` excludes products containing any listed allergen. Unknown category, tag or allergen → 422 `"Filtre inconnu : <valeur>"`.
  - `GET /api/products/{slug}` → detail; unpublished or missing → 404 `"Produit introuvable"`.
  - `GET /api/showcase` → published + featured, available first then sold-out, each group by position.

- [ ] **Step 1: Write failing tests**: filters (tag AND, `without=gluten,lait` as two params), 422 on unknown value, unpublished hidden in list and detail, showcase ordering, and `test_sold_out_yesterday_is_available_today` (sold_out_on = 2026-12-17, `get_today` → 2026-12-18 → `sold_out: false`).
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** (eager-load relations; no N+1 on the list).
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(api): catalogue public avec filtres et vitrine du jour`

### Task 7: Admin catalogue API

**Files:**
- Create: `backend/app/catalog/router_admin.py` (extend `schemas.py`, `service.py`)
- Test: `backend/tests/test_catalog_admin.py`

**Interfaces:**
- Produces:
  - `GET /api/admin/products` → all products (published or not) as `ProductAdmin` = detail + `published, position`.
  - `POST /api/admin/products`, `PUT /api/admin/products/{id}` with `ProductIn {name, description, price_cents>0, portion ≤60, ingredients, category_id, tag_ids[], allergen_codes[], featured, published}`; `slug` generated from name (`slugify`, ASCII, unique with `-2`, `-3` suffix); a new product gets `position = max+1` in its category.
  - `DELETE /api/admin/products/{id}` → 204, also deletes its photo files (Task 8 `delete_photo`).
  - `PUT /api/admin/products/{id}/sold-out {sold_out: bool}` → sets `sold_out_on = today_paris()` or `NULL`.
  - `PUT /api/admin/products/order {category_id, product_ids: [...]}` → rewrites positions; ids not all in that category → 422.
  - CRUD `/api/admin/categories` (`{name, position}`) and `/api/admin/tags` (`{name}`); delete category with products → 409 `"Cette catégorie contient encore des produits"`; deleting a tag removes its links.

- [ ] **Step 1: Write failing tests** for each route, slug collision (`Baguette` twice → `baguette`, `baguette-2`), sold-out toggle with `get_today` overridden, 409 on category delete, 422 on bad allergen code / bad order ids.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS (including `test_admin_routes_protected.py`).
- [ ] **Step 5: Commit** — `feat(api): gestion du catalogue par le boulanger`

### Task 8: Photo upload and media

**Files:**
- Create: `backend/app/media/storage.py`, `backend/app/media/router_admin.py`; mount `StaticFiles(directory=MEDIA_DIR)` at `/media` in `main.py`
- Test: `backend/tests/test_photos.py`

**Interfaces:**
- Produces: `WIDTHS = (480, 960, 1600)`; `save_photo(data: bytes) -> str` (returns a new `uuid4().hex` key, writes `products/<key>-<w>.webp` for each width, never upscaling, EXIF-rotated, quality 82); `delete_photo(key: str) -> None` (missing files ignored).
- Route: `POST /api/admin/products/{id}/photo` multipart field `file` (+ optional form field `credit`) → 200 `ProductAdmin`. Size > 5 MB → 413 `"Image trop lourde (5 Mo maximum)"`; Pillow cannot open it or format not in `{JPEG, PNG, WEBP}` → 415 `"Format accepté : JPEG, PNG ou WebP"`. On success the old photo files are deleted **after** the new ones are written; on failure nothing changes.

- [ ] **Step 1: Write failing tests** (tmp `MEDIA_DIR`): valid PNG 2000×1500 → three files with widths 480/960/1600; 300 px-wide image → no file wider than 300; text renamed `photo.jpg` → 415 and previous photo still present; 6 MB payload → 413; GIF → 415; replacing deletes the old files; deleting the product deletes its files.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(api): envoi et redimensionnement des photos produits`

### Task 9: Demo data, CLI and startup

**Files:**
- Create: `backend/app/seed/data.py`, `backend/app/seed/photos/*` (source images), `backend/app/seed/run.py`, `backend/entrypoint.sh`; extend `backend/app/cli.py`; add `GET /api/credits` in `catalog/router_public.py`
- Test: `backend/tests/test_seed.py`

**Interfaces:**
- Produces: `seed_if_empty(db) -> bool` (only when `products` is empty); `reset_demo(db) -> None` (truncate catalogue, hours, exceptions, delete media, then seed); CLI `python -m app.cli ensure-admin|seed|reset-demo`. `entrypoint.sh`: `alembic upgrade head && python -m app.cli ensure-admin && python -m app.cli seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000` (`--reload` when `APP_ENV=dev`).
- `GET /api/credits` → distinct `photo_credit` values of published products with a photo, sorted.
- Demo content (builder writes the copy, in the DA's tone, no fake reviews): categories `Pains`, `Viennoiseries`, `Pâtisseries`, `Salé`; tags `Nouveau`, `De saison`, `Bio`, `Fait maison`; **20 products** with correct allergens and ingredients (e.g. Baguette tradition 1,30 € 250 g, Croissant au beurre 1,40 €, Pain au chocolat 1,50 €, Paris-Brest 4,80 € « pour 1 personne », Pain de seigle 3,90 € 400 g, Flan pâtissier, Tarte au sucre — Dunkerque nod —, Craquelin…); 6 featured; weekly hours = Task 3 fixture; one upcoming exception (`24 décembre, 07:00–16:00, "Réveillon"`). Photos: free-licence files (Wikimedia Commons CC0 / CC BY / CC BY-SA, or Unsplash licence) downloaded once into `seed/photos/`, each with its credit `"<Auteur>, <licence>, via <source>"` in `data.py`; seeding passes them through `save_photo`.

- [ ] **Step 1: Write failing tests**: `seed_if_empty` on empty DB → 20 products, 6 featured, all with photo and credit; second call → `False`, still 20; `reset_demo` after editing a product restores the original; every seeded product's allergens are valid codes; `/api/credits` non-empty.
- [ ] **Step 2: Run** → FAIL.
- [ ] **Step 3: Implement** and add sources/credits.
- [ ] **Step 4: Run** tests → PASS; then `docker compose down -v; docker compose up --build api` and check `http://localhost:8000/api/products` returns 20 items and `/api/docs` loads.
- [ ] **Step 5: Commit** — `feat(api): données de démo, commandes ensure-admin/seed/reset-demo`

### Task 10: Mockups of the remaining screens (owner validation gate)

**Files:**
- Create: `design/mockups/{produits,fiche-produit,la-maison,infos,admin-produits,admin-formulaire,admin-horaires}.html` (static HTML+CSS, same tokens and fonts as §5.1, stand-in photos from `backend/app/seed/photos/`)

**Interfaces:**
- Consumes: the home-page direction « La Devanture » (§5.1) and the page contents of §5.2/§5.4.
- Produces: validated layouts that Tasks 13–18 implement. Constraints: the catalogue stays in the **price-tag** language (never a generic card grid); allergen filter visible; the Infos page holds the SVG district map (§6.10); admin = same palette and fonts, plain functional layout (§6.12); each mockup shown at 1440 px and 390 px.

- [ ] **Step 1:** Write the seven mockups.
- [ ] **Step 2:** Check each at 1440 and 390 px in a browser: nothing overflows, text contrast ≥ 4.5:1 on green and cream.
- [ ] **Step 3: Stop and show them to the project owner.** Apply requested changes; do not start Task 13 until the owner says they are approved.
- [ ] **Step 4: Commit** — `docs(design): maquettes des pages validées`

### Task 11: Frontend skeleton, tokens and API client

**Files:**
- Create: `frontend/*` scaffold (Vite vue-ts), `frontend/Dockerfile`, `src/router.ts`, `src/api/{client,types}.ts`, `src/lib/{format,status,filters}.ts`, `src/styles/{tokens,base}.css`; add `web` service to `docker-compose.yml` (port 5173, proxies `/api` and `/media` to `http://api:8000`)
- Test: `src/lib/format.spec.ts`, `src/lib/status.spec.ts`, `src/lib/filters.spec.ts`

**Interfaces:**
- Consumes: API shapes of Tasks 5–6 (mirror them as TS types in `types.ts`: `Status, Hours, ProductSummary, ProductDetail, Category, Tag, Allergen, Photo`).
- Produces:
  - `api.get<T>(path: string, params?: Record<string, string | string[]>): Promise<T>`, `api.send<T>(method, path, body?)`, `api.upload<T>(path, form: FormData)`; non-2xx → throws `ApiError {status, detail}`; always `credentials: 'same-origin'`.
  - `formatPrice(cents: number): string` → `"1,30 €"`; `splitPrice(cents) -> {euros: string, cents: string}` → `{euros: "1", cents: ",30 €"}`; `formatTime("07:00") -> "7h00"`.
  - `statusLabel(s: Status, now: Date): string` → open: `"Ouvert — ferme à 19h30"`; next opening today: `"Fermé — ouvre à 15h30"`; tomorrow: `"Fermé — ouvre demain à 7h00"`; within 6 days: `"Fermé — ouvre mardi à 7h00"`; later: `"Fermé — ouvre le 17 août à 7h00"`; none: `"Fermé"`. Day comparison in `Europe/Paris` (`Intl.DateTimeFormat` with `timeZone`).
  - `filtersFromQuery(q: LocationQuery) -> {category?: string, tags: string[], without: string[]}` and `filtersToQuery(f) -> LocationQuery` (round-trip, empty arrays omitted).
  - `tokens.css`: CSS variables `--green, --gold, --cream, --available, --font-display, --font-text`, spacing and type scale.
  - Routes: `/`, `/produits`, `/produits/:slug`, `/la-maison`, `/infos`, `/admin/connexion`, `/admin/*` (guarded later), catch-all 404.

- [ ] **Step 1: Write failing Vitest specs** with the exact strings above (include `formatPrice(130)`, `formatPrice(1050)` → `"10,50 €"`, and a `statusLabel` case where `now` is `2026-12-17T23:30:00Z` (= 00:30 Paris on Dec 18) with `next_opening` `2026-12-18T07:00:00+01:00` → `"Fermé — ouvre à 7h00"`, not « demain »).
- [ ] **Step 2: Run** `docker compose run --rm web npm run test -- --run` → FAIL.
- [ ] **Step 3: Implement**; configure ESLint + Prettier + `vue-tsc --noEmit`.
- [ ] **Step 4: Run** tests, `npm run lint`, `npm run typecheck` → PASS.
- [ ] **Step 5: Commit** — `feat(web): socle Vue, client API et utilitaires`

### Task 12: Layout — header with open status, footer

**Files:**
- Create: `src/App.vue`, `src/components/{SiteHeader,SiteFooter,OpenStatus}.vue`
- Test: `src/components/OpenStatus.spec.ts`

**Interfaces:**
- Consumes: `api.get<Status>('/status')`, `statusLabel`.
- Produces: `<OpenStatus>` fetches on mount and every 60 s (interval cleared on unmount), renders dot (`--available` when open) + label, `aria-live="polite"`; on API error renders nothing. `<SiteFooter>` shows address (street + district), nav links, the credits on **one line** from `/api/credits`, and a discreet « Espace boulanger » link to `/admin/connexion`. Mobile: header becomes a full-screen menu behind a button with `aria-expanded`.

- [ ] **Step 1: Write failing spec**: mocked API open → text `"Ouvert — ferme à 19h30"` and dot class `is-open`; fake timers advance 60 s → API called twice; API error → empty.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): en-tête avec statut d'ouverture et pied de page`

### Task 13: Home page — devanture hero and today's showcase

**Files:**
- Create: `src/components/{DevantureHero,PriceTag,ProductPhoto}.vue`, `src/views/HomeView.vue`
- Test: `src/components/PriceTag.spec.ts`, `src/views/HomeView.spec.ts`

**Interfaces:**
- Consumes: `/showcase`, `/status`, `/categories`, `splitPrice`, Task 10 mockups.
- Produces: `<PriceTag :product="ProductSummary" />` (cream tag, cut corners, eyelet, euros big in Rozha One, cents small, name below, `RouterLink` to the product, `.is-sold-out` = dimmed + price struck + visually-hidden « épuisé »); `<ProductPhoto :photo :alt :sizes>` (`srcset` from s480/s960/s1600, lazy except hero); `<DevantureHero>` (darkened full-bleed photo, double gold rule, name on an SVG `textPath` arc, « BOULANGERIE · PÂTISSERIE », button « Voir la vitrine du jour » scrolling to the showcase; the arc text is also in an `<h1>` for screen readers).

- [ ] **Step 1: Write failing specs**: PriceTag renders `1` and `,30 €` and link `/produits/baguette-tradition`; sold-out variant has `is-sold-out` and the text « épuisé »; HomeView with mocked showcase lists available tags before sold-out ones.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** to the mockup. **Step 4: Run** → PASS, and check in the browser at 1440 and 390 px.
- [ ] **Step 5: Commit** — `feat(web): page d'accueil devanture et vitrine du jour`

### Task 14: Catalogue page with filters

**Files:**
- Create: `src/views/ProductsView.vue`, `src/components/AllergenBadges.vue`
- Test: `src/views/ProductsView.spec.ts`

**Interfaces:**
- Consumes: `/products` with params, `/categories`, `/tags`, `/allergens`, `filtersFromQuery/filtersToQuery`, `PriceTag`.
- Produces: products grouped under category headings; tag filters (AND) and « Sans … » allergen filters as toggle buttons (`aria-pressed`); state lives in the URL query (`router.replace`), so a filtered URL can be shared and reloaded; empty result → « Aucun produit ne correspond à ces filtres » + « Effacer les filtres » button.

- [ ] **Step 1: Write failing spec**: toggling « Sans gluten » calls the API with `without=gluten` and the URL query gets `without=gluten`; mounting with `?tag=bio&tag=nouveau` pre-selects both; empty list shows the message.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): catalogue avec filtres étiquettes et allergènes`

### Task 15: Product page

**Files:**
- Create: `src/views/{ProductView,NotFoundView}.vue`
- Test: `src/views/ProductView.spec.ts`

**Interfaces:**
- Consumes: `/products/{slug}`, `ProductPhoto`, `AllergenBadges`, `formatPrice`.
- Produces: photo, name (h1), price, portion, description, « Ingrédients », « Allergènes » (all 14 never listed: only those present; none → « Aucun allergène réglementaire »), tags, today's availability (« Disponible aujourd'hui » / « Épuisé aujourd'hui — revenez demain »); 404 → `NotFoundView` with link back to the catalogue; `document.title` = `"<nom> — Au Pain de Dunkerque"`.

- [ ] **Step 1: Write failing spec** for a product with gluten + lait, a sold-out product, and a 404.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): fiche produit`

### Task 16: La Maison and Infos pratiques

**Files:**
- Create: `src/views/{MaisonView,InfosView}.vue`, `src/components/{HoursTable,QuarterMap}.vue`
- Test: `src/components/HoursTable.spec.ts`

**Interfaces:**
- Consumes: `/hours`, `/status`, `formatTime`.
- Produces: `<HoursTable :weekly :today-weekday>` (lundi→dimanche, two slots as `7h00 – 13h00 · 15h30 – 19h30`, closed day « Fermé », today highlighted); upcoming exceptions list (« 24 décembre — Réveillon : 7h00 – 16h00 », « du 1er au 15 août — Congés d'été : fermé »); `<QuarterMap>` inline SVG of a stylised district in the DA (gold rules, the shop marked), no external call, `role="img"` with a French `aria-label`. La Maison: fictional history text, no figures presented as real facts.

- [ ] **Step 1: Write failing spec**: HoursTable renders Monday « Fermé », Tuesday two slots, highlights today.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): pages La Maison et Infos pratiques`

### Task 17: Back-office — login and products

**Files:**
- Create: `src/stores/auth.ts`, `src/admin/{AdminLayout,LoginView,ProductsAdmin,ProductForm}.vue`; router guard
- Test: `src/admin/ProductsAdmin.spec.ts`, `src/stores/auth.spec.ts`

**Interfaces:**
- Consumes: `/auth/*`, `/admin/products*`, `/admin/categories`, `/tags`, `/allergens`.
- Produces: `useAuthStore()` with `email: string | null`, `check(): Promise<boolean>` (calls `/auth/me`), `login(email, password)`, `logout()`; guard redirects `/admin/*` to `/admin/connexion?redirect=…` when `check()` is false; any `ApiError` 401 in admin → back to login. ProductsAdmin: list by category with photo thumbnail, price, published and featured badges, **sold-out toggle** (one click, optimistic, reverted on error), up/down reorder buttons (keyboard accessible, no drag-only), edit/delete (confirm dialog). ProductForm: every field of §5.3, allergens as 14 checkboxes, photo upload with preview and the API's 413/415 message shown under the field.

- [ ] **Step 1: Write failing specs**: auth store `check()` false on 401; sold-out toggle calls `PUT /admin/products/3/sold-out {sold_out: true}` and reverts on error; form shows « Image trop lourde (5 Mo maximum) » on a 413.
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement** to the admin mockups. **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): espace boulanger, connexion et produits`

### Task 18: Back-office — categories, tags, hours, exceptions

**Files:**
- Create: `src/admin/{CategoriesTagsAdmin,HoursAdmin,ExceptionsAdmin}.vue`
- Test: `src/admin/HoursAdmin.spec.ts`, `src/admin/ExceptionsAdmin.spec.ts`

**Interfaces:**
- Consumes: `/admin/categories`, `/admin/tags`, `/admin/hours/weekly`, `/admin/exceptions`.
- Produces: HoursAdmin edits the 7 days (0–2 slots each, « Fermé » toggle) and saves the whole week; ExceptionsAdmin creates/edits/deletes an exception with dates, label, and « Fermé toute la journée » **or** 1–2 special slots; API 422/409 messages shown next to the form; category delete 409 shown as a message, not a crash.

- [ ] **Step 1: Write failing specs**: saving a week sends 7 entries with Monday `slots: []`; exception form with « Fermé » checked sends `closed: true, slots: []`; a 409 response shows « Cette période chevauche une exception existante ».
- [ ] **Step 2: Run** → FAIL. **Step 3: Implement.** **Step 4: Run** → PASS.
- [ ] **Step 5: Commit** — `feat(web): gestion des catégories, étiquettes et horaires`

### Task 19: End-to-end tests, CI and README

**Files:**
- Create: `frontend/playwright.config.ts`, `frontend/e2e/{visitor,admin}.spec.ts`, `.github/workflows/ci.yml`, `README.md`

**Interfaces:**
- Consumes: the whole stack via `docker compose up` with demo data.
- Produces:
  - `visitor.spec.ts`: home shows the header status and at least one price tag; open a product from the showcase and see its allergens; on `/produits` toggle « Sans gluten » and check no listed product shows the gluten badge, and the URL contains `without=gluten`.
  - `admin.spec.ts`: log in with `ADMIN_EMAIL/ADMIN_PASSWORD` from `.env.example`; mark « Croissant au beurre » sold out; the public home shows its tag as sold out; log out. Runs `python -m app.cli reset-demo` in `beforeAll`.
  - `ci.yml` on push and PR: job `api` (postgres:17 service, `ruff check`, `pytest`), job `web` (`npm ci`, lint, typecheck, `vitest --run`, `vite build`), job `e2e` (`docker compose up -d --build`, wait for `/api/health`, `npx playwright test`).
  - `README.md` (French): what the project is and why (portfolio, fictional bakery), screenshots (home 1440 + mobile 390, catalogue, admin), stack and architecture diagram (text), PowerShell commands: `Copy-Item .env.example .env`, `docker compose up --build`, URLs (site `http://localhost:5173`, API docs `http://localhost:8000/api/docs`), demo login, `docker compose exec api python -m app.cli reset-demo`, how to run tests, photo credits note.

- [ ] **Step 1: Write the Playwright specs.**
- [ ] **Step 2: Run** `docker compose up -d --build` then `npx playwright test` → PASS (fix any real defect found in the owning task's code, with a unit test).
- [ ] **Step 3: Write `ci.yml`**; once the owner agrees to push, push the branch and check all three jobs are green.
- [ ] **Step 4: Write README** with screenshots taken from the running app.
- [ ] **Step 5: Commit** — `ci: tests de bout en bout, intégration continue et README`
