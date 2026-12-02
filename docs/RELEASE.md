# Release and Deployment Runbook

The project owner maintains this runbook. It records what the repository confirms, what still needs owner verification, and the gates every production release must pass. AI agents never deploy or access production (see [AGENTS.md](../AGENTS.md)).

**Labels used below:**
- **[Owner-stated]**: a requirement or fact stated by the project owner, not verifiable from the repository.
- **[Repo-verified]**: verified by inspecting the repository.
- **[Proposed]**: a recommended future direction, not yet implemented or validated. It does not imply owner approval unless that is documented explicitly.
- **[Pending]**: requires owner verification on the production system.

## 1. Current deployment model

| Aspect | Status | Notes |
|---|---|---|
| Development happens locally using Docker | [Owner-stated] | Services `db`, `web`, `frontend` in `docker-compose.yml`. `web` uses `app.settings.dev` [Repo-verified] |
| Application code is versioned in GitHub | [Owner-stated] | `main` is the primary branch. The release branching and merge workflow is not documented |
| The owner updates production manually from the repository | [Owner-stated] | No CI/CD configuration exists [Repo-verified] |
| Exact production deploy commands (pull, install, migrate, collectstatic, restart) | [Pending] | No documented or verified procedure |
| Active production configuration (`app.settings.production` or another module) | [Pending] | `app/settings/production.py` exists [Repo-verified]. Which module is active is unverified |
| WSGI entry point `app.wsgi.application` | [Pending] | Set in `base.py`. `app/wsgi.py` exists locally but is not tracked [Repo-verified] |
| Hosting stack (VM, OS, Gunicorn, Nginx, PostgreSQL) | [Pending] | Mentioned only in the historical README |
| Rollback procedure | [Pending] | Not defined (see §6) |

## 2. Release gates

A production release must not proceed until every applicable gate is closed. All gates are **Open** as of Phase 02.

| # | Gate | Closure criteria | Status |
|---|---|---|---|
| 1 | Historical migration reconciliation | `home` migrations 0003–0019 are reconciled with the production `django_migrations` records and schema, then tracked in Git | Open |
| 2 | Clean-checkout startup | A fresh clone starts locally using documented steps, including a tracked WSGI module | Open |
| 3 | Docker secret exclusion | The build context excludes `.env`, `.git` and media. Compose variable interpolation warnings are resolved | Open |
| 4 | Static asset configuration | One source and one collection destination, with `collectstatic` producing `css/tailwind.min.css` under production settings (see §3) | Open |
| 5 | Production security verification | `DEBUG`, allowed hosts, HTTPS, HSTS, secure cookies and security headers verified (see §5) | Open |
| 6 | Private media and MVP authorization | Smart Accounting access boundaries reviewed. Classification and exposure of the tracked PDFs decided | Open |
| 7 | Dependency reproducibility | Python dependencies fully pinned and an npm lockfile tracked | Open |
| 8 | Applicable automated tests | `python manage.py test` passes for the affected apps (9 tests currently exist). CI planned in Phase 03B | Open |
| 9 | Bilingual rendering | Affected pages render correctly at `/…` (EN) and `/es/…` (ES) | Open |
| 10 | SEO and analytics preservation | Titles, meta, canonical, `hreflang`, sitemap and robots unchanged unless intended. GTM `dataLayer` events intact | Open |

## 3. Static asset policy

**Current state [Repo-verified], unresolved:**

| Settings | `STATICFILES_DIRS` (source) | `STATIC_ROOT` (collection) |
|---|---|---|
| `base.py` | `<repo>/static` | `<repo>/staticfiles` |
| `dev.py` | `<repo>/app/static` | `<repo>/static` |
| `production.py` | `<repo>/static` | `<repo>/app/static` |

- Development and production use opposite source and destination directories.
- Both `static/` and `app/static/` contain tracked files.
- `MEDIA_ROOT` also differs: `<repo>/media` in `dev.py`, `<repo>/app/media` in `base.py` and `production.py`. Both directories contain tracked files.
- Tailwind compiles to `app/static/css/tailwind.min.css`, which only exists under `app/static/`. With production settings, `collectstatic` reads from `<repo>/static`, so it cannot obtain `tailwind.min.css` from its configured project-level source.
- In non-`DEBUG` mode, `app/urls.py` serves `/static/` and `/media/` through Django's `serve` view. Whether Nginx intercepts these paths first is **[Pending]**.

**Policy:**

- Keep the compiled Tailwind artifact (`app/static/css/tailwind.min.css`) versioned in Git for the current manual deployment model.
- Do not change static settings or move static files outside an approved phase.
- **[Proposed]**, not implemented or validated: one first-party static source directory and one disposable, untracked collection destination, consistent across all settings modules. It stays proposed until it is implemented and `collectstatic` has been validated under production settings (Phase 03A/03B).

## 4. Content publishing

- **Source code** (models, templates, CSS, translations) is deployed from Git.
- **Wagtail content** does not ship with code deploys:
  - Page records, revisions, translations, redirects, and image/document metadata are stored in PostgreSQL.
  - The actual image and document files live in the configured media storage (`MEDIA_ROOT`).
- **Tracked media [Repo-verified]:** some media files are currently tracked in Git under `media/` and `app/media/`, including the 18 Smart Accounting PDFs. Their classification (public, sample or confidential) is **[Pending]**.
- Agents may prepare content and local drafts within an approved scope (see [AGENTS.md](../AGENTS.md)). Production drafts, previews and publishing are controlled exclusively by the project owner.
- When a release adds or changes page models, deploy the code and apply the migrations first. Then create and publish the content through Wagtail Admin, checking both EN and ES pages and their translation relationship.
- Wagtail revisions are the primary way to restore page content.

## 5. Production verification checklist [Pending]

The owner completes this checklist directly on the production system. Record results outside the repository if they contain sensitive values. Never paste secrets, IPs or credentials into this file.

- [ ] Active deployed commit (compare it with the `main` history)
- [ ] Runtime versions: Python, Django, Wagtail, PostgreSQL, Nginx, Gunicorn
- [ ] Active `DJANGO_SETTINGS_MODULE`
- [ ] WSGI target and the source of the `app/wsgi.py` used in production
- [ ] Deployed migration files and their checksums (especially `home/migrations`)
- [ ] Applied migration records (`django_migrations`) for every app
- [ ] Database schema consistency with the models and migration files
- [ ] Backup availability and a tested restore (database and media)
- [ ] Nginx `/static/` and `/media/` mappings and their filesystem targets
- [ ] HTTPS redirect behaviour, HSTS and security headers
- [ ] Session and CSRF cookie security flags
- [ ] Smart Accounting access boundaries (authentication and per-user authorization)
- [ ] Classification of the 18 tracked Smart Accounting PDFs and whether they are publicly reachable
- [ ] Historical Docker image distribution (whether any image containing `.env`, `.git` or media was pushed or shared)
- [ ] GTM container loading and conversion events (WhatsApp, email, Calendly) in production only. Also check whether GTM loads in development and Wagtail previews
- [ ] EN/ES translation relationships for all public pages

## 6. Rollback

**No rollback procedure is currently defined or verified. [Pending]**

Principles the owner should adopt when defining one:

- Record the currently deployed commit before every release so code can be returned to it.
- Take and confirm a database (and, where relevant, media) backup before applying migrations.
- Treat migrations as potentially irreversible. Prefer additive, backward-compatible schema changes so the previous code still runs against the new schema.
- Code rollback and content rollback are separate. Restore content through Wagtail revisions, not through Git.
- After any rollback, re-check the bilingual pages, SEO metadata and analytics events.
- The project owner carries out and approves every rollback.
