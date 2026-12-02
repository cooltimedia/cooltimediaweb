# Cooltimedia Web

Source code for https://cooltimedia.com, a bilingual (English/Spanish) website built with Django, Wagtail CMS and Tailwind CSS.

- AI-assisted development rules: [AGENTS.md](AGENTS.md)
- Release gates and deployment runbook: [docs/RELEASE.md](docs/RELEASE.md)
- Core Purpose, Core Values, positioning and editorial guidelines: [docs/BRAND.md](docs/BRAND.md)

## Positioning

Cooltimedia offers **Python-based Software & Data Engineering**. Its primary services are:

- Django Development
- Data Engineering
- Python Automation
- API Integration

The content strategy rests on three pillars:

1. **Service pages** presenting engineering capabilities.
2. **Projects and case studies** showing professional experience since 2016, aimed at company decision-makers, technology leaders and consulting firms. This will eventually replace Solutions Lab in the public navigation (not implemented yet).
3. **Technical blog** demonstrating expertise and supporting organic search.

## Technology stack

| Layer | Technology |
|---|---|
| Language | Python 3.12 (Docker image `python:3.12-slim`) |
| Framework / CMS | Django 6.0.2, Wagtail 7.3 (`requirements.web.txt`) |
| CSS | Tailwind CSS v4, built with Node (`frontend/`) |
| Database | PostgreSQL (Docker image `postgres:16` locally) |
| Local environment | Docker Compose |
| Version control | GitHub |

Production hosting details are recorded in [docs/RELEASE.md](docs/RELEASE.md) and still need owner verification.

## Repository structure

```
app/                    Project package: settings (base, dev, production), urls, middleware,
                        sitemaps, shared templates (base.html, includes/), static assets
home/                   Wagtail page models and templates (home, services, solutions, legal, contact)
base/                   Shared models and template tags (SEO, navigation)
blog/                   Blog index and blog page models
search/                 Site search view
mvp_smart_accounting/   Smart Accounting MVP   (routes: /demo/smart-accounting/)
mvp_qflow_core/         QFlow queue MVP        (routes: /demo/qflow/)
mvp_data_connectors/    Data Connectors MVP
mvp_gifts/              Gifts MVP              (routes: /gifts/)
frontend/               Tailwind source (src/), config and npm scripts
locale/es/LC_MESSAGES/  Spanish gettext catalog (django.po / django.mo)
formats/                Locale format modules (en, es, es_PA)
static/                 Tracked static assets (see static asset policy in docs/RELEASE.md)
media/                  Uploaded media (partially tracked)
docker-compose.yml      Local services: db, web, frontend
Dockerfile              Python image for the web service
requirements.web.txt    Python application dependencies
requirements-server.txt Server host packages (certbot and system Python libs). Not the app dependencies
```

## Existing applications

All existing applications, models, database tables, URLs and functionality must be preserved.

- **home**: `HomePage`, `ServicesPage`, `ServicePage`, `SolutionsPage`, `SmartQueueMVPPage`, `SmartAccountingMVPPage`, `ContactPage`, `PrivacyPolicyPage`, `TermsServicePage`, `CorporateSocialResponsibility`.
- **blog**: `BlogIndexPage`, `BlogPage` (with `wagtail-metadata`).
- **base**: shared models plus `seo_tags` and `navigation_tags`.
- **MVPs**: Smart Accounting, QFlow, Data Connectors and Gifts (the Solutions Lab demos).

## Known clean-checkout blockers

**A fresh clone is not currently guaranteed to start.** Resolve these issues (planned for Phase 03A) before relying on any local workflow below:

1. **Incomplete migration history.** `home/migrations/0003`–`0019` exist only locally and are excluded by `.gitignore`. The migration history and actual schema in production are unverified.
2. **Missing WSGI module.** `app/settings/base.py` sets `WSGI_APPLICATION = "app.wsgi.application"`, but `app/wsgi.py` is ignored and not tracked.
3. **Docker Compose variable warnings.** Compose reports unresolved variables, possibly caused by literal `$` characters in the local environment file.
4. **Docker build-context security.** `.dockerignore` does not exclude `.env`, `.git` or `app/media`, so the `Dockerfile`'s `COPY . /app` can bake secrets, repository history and media into the image. **Do not build Docker images until these exclusions are implemented and verified.**
5. **Reproducibility.** Only `Django==6.0.2`, `wagtail==7.3` and `qrcode==8.2` are pinned in `requirements.web.txt`. The rest use `>=`. `frontend/package-lock.json` is not tracked.
6. **No CI.** There is no automated test pipeline.

## Local development

> **Status: reference only, not verified on a clean checkout.** Before building or starting the `web` service, resolve blocker 4 (build-context exclusions for `.env`, `.git` and `app/media`) and blockers 1–3. Until then, do not build images, start containers or apply migrations.

Configuration comes from a local, untracked `.env` file read by Docker Compose and Django. Ask the project owner for the required variable names. Never commit this file or paste its values.

### Docker services (`docker-compose.yml`)

| Service | Image / build | Purpose |
|---|---|---|
| `db` | `postgres:16` | PostgreSQL with a named volume `pgdata`, port 5432 |
| `web` | `Dockerfile` (`python:3.12-slim`) | `python manage.py runserver 0.0.0.0:8000` with `DJANGO_SETTINGS_MODULE=app.settings.dev` and the repo bind-mounted at `/app` |
| `frontend` | `node:20-alpine` | `npm install && npm run dev` in `frontend/` (Tailwind watch mode) |

Once the blockers are resolved and the build-context exclusions are verified, the usual commands will be `docker compose up` and `docker compose exec web python manage.py <command>`. Use only a disposable local database.

## Dependency management

- Python application dependencies: `requirements.web.txt` (installed by the `Dockerfile`). Pinned: `Django==6.0.2`, `wagtail==7.3`, `qrcode==8.2`. All others have only minimum versions.
- `requirements-server.txt` lists host-level packages (certbot etc.), not application dependencies.
- Node dependencies: `frontend/package.json` (dev dependencies only). There is no tracked lockfile.
- Do not add dependencies without approval.

## Tailwind workflow

- Source: `frontend/src/input.css`, `frontend/src/components.css` and `frontend/tailwind.config.js`.
- Output: `app/static/css/tailwind.min.css`, loaded by `app/templates/base.html`. **This compiled file is versioned** for the current manual deployment model.
- Scripts in `frontend/package.json`:
  - `npm run build`: one-off minified build.
  - `npm run dev`: watch mode (used by the `frontend` Compose service).
- Commit the rebuilt artifact together with the source change. Never hand-edit the compiled file.

## Wagtail editorial workflow

- Wagtail Admin (`/admin/`) is the publishing tool. Django admin lives at `/django-admin/`.
- Page records, revisions, translations and media metadata are stored in PostgreSQL. The image and document files live in the configured media storage. Deploying code does not publish content.
- Agents may prepare content and local drafts within an approved scope. Production drafts, previews and publishing are controlled exclusively by the project owner.
- Much of the service marketing copy is currently hard-coded in templates. CMS-managed service content will be introduced incrementally, starting with a bilingual Data Engineering pilot (Phase 04).

## English and Spanish conventions

- English is the default language at `/`. Spanish is served under `/es/` (`i18n_patterns` with `prefix_default_language=False`).
- `robots.txt`, `sitemap.xml`, `admin/`, `django-admin/`, `documents/` and `language/set/` are not language-prefixed.
- Template strings: gettext, catalog at `locale/es/LC_MESSAGES/django.po` (compile to `django.mo`).
- Wagtail pages: `WAGTAIL_I18N_ENABLED` with `wagtail.locales` and `wagtail.contrib.simple_translation`. Each EN page should keep its ES translation relationship.
- `base.html` emits canonical and `hreflang` alternate links from these translation relationships.

## Testing and validation

There are nine test methods: four in `app/tests.py` and five in `home/tests.py`. The other apps' `tests.py` files contain no tests, and `search/` has no `tests.py`. These commands are standard, but **they have not been verified on a clean checkout** (see the blockers above):

```bash
python manage.py check
python manage.py test
python manage.py makemigrations --check --dry-run   # unreliable for `home` until migrations are reconciled
python manage.py compilemessages                    # after editing django.po
cd frontend && npm run build                        # after Tailwind source changes
```

Choose validation in proportion to the change, as described in [AGENTS.md](AGENTS.md).

## Historical server setup notes (unverified)

The previous README described a production host on a Google Compute Engine VM (Ubuntu 24.04) running Gunicorn, Nginx and PostgreSQL. These notes are kept for reference only. **They have not been verified against the current production server.** The original reference to `requirements.txt` has been corrected to `requirements.web.txt`.

```bash
sudo apt update
sudo apt install -y python3-full python3-venv python3-pip build-essential \
  libpq-dev postgresql postgresql-contrib nginx nodejs git

cd <deployment-directory>
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.web.txt
```

Release and deployment are covered in [docs/RELEASE.md](docs/RELEASE.md).

## Roadmap

| Phase | Scope | Status |
|---|---|---|
| 01 | Repository Discovery | Complete |
| 01B | Independent Technical Review | Complete |
| 02 | AI Development Foundation | Current |
| 03A | Development Stabilization | Planned |
| 03B | Release Quality | Planned |
| 04 | Wagtail Content Pilot | Planned |
| 05 | Service Pages | Planned |
| 06 | Projects and Case Studies | Planned |
| 07 | Technical Blog | Planned |
| 08 | SEO and Performance | Planned |
