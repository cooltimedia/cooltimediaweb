# AGENTS.md — Cooltimedia

This is the authoritative instruction file for AI-assisted development (Claude Code, OpenAI Codex, ChatGPT). See `README.md` for setup and known blockers, and `docs/RELEASE.md` for release gates and deployment.

## Project
- Production website https://cooltimedia.com, positioned as Python-based Software & Data Engineering: Django Development, Data Engineering, Python Automation and API Integration.
- Stack: Python 3.12, Django, Wagtail CMS, Tailwind CSS v4, PostgreSQL, Docker (local development only), GitHub.
- `app/`: project package (settings `base`/`dev`/`production`, `urls.py`, middleware, sitemaps, shared templates). `manage.py` defaults to `app.settings.dev`.
- `home/`: Wagtail pages (home, services, solutions, legal, contact). Page models, including `ServicePage`, are in `home/models.py`. `blog/`, `base/` (shared models, SEO and navigation template tags), `search/`.
- `mvp_smart_accounting/`, `mvp_qflow_core/`, `mvp_data_connectors/`, `mvp_gifts/`: existing MVPs. Preserve their models, tables, URLs and behaviour. Change them only when the task explicitly requires it.
- `frontend/`: Tailwind source and config. `locale/es/`: gettext catalog. `formats/`: locale formats.

## Conventions
- URLs: English is the default with no prefix (`/`), Spanish lives under `/es/` (`i18n_patterns`, `prefix_default_language=False`). Keep `robots.txt`, `sitemap.xml`, `admin/`, `django-admin/`, `documents/` and `language/set/` outside the i18n routes.
- Translations: template strings go through gettext (`locale/es/LC_MESSAGES/django.po`, then compile `.mo`). Wagtail pages use locales and translation relationships (`wagtail.locales`, simple_translation).
- Django/Wagtail: follow existing patterns, keep changes minimal and add no dependencies without approval. Wagtail Admin remains the editorial tool. Introduce CMS-managed service content incrementally.
- Migrations: `home` migrations 0003–0019 exist only locally (ignored by Git) and production state is unverified. Do not create `home` migrations until the history is reconciled. Never edit, squash or delete applied migrations.
- Tailwind: edit `frontend/src/*.css` and `frontend/tailwind.config.js`. The compiled `app/static/css/tailwind.min.css` is versioned on purpose. Rebuild it with `npm run build` and never hand-edit it.
- Content: much of the service copy is hard-coded in templates. Within an approved scope, agents may prepare content and create drafts in a local environment. Production publishing (create, publish, unpublish) is controlled exclusively by the project owner.
- SEO and analytics: preserve URLs, page titles and metadata, canonical and `hreflang` links, sitemap, robots behaviour, and the GTM `dataLayer` contract (`data-analytics-event` click events in `app/templates/base.html`).

## Brand
- Consult `docs/BRAND.md` before working on commercial content, service pages, case studies, technical articles, CTAs or other customer-facing experiences.
- Preserve the Core Purpose and Core Focus, and align relevant architectural and development decisions with the five Core Values.
- Solutions Lab Mindset is an engineering and innovation principle. It applies regardless of the future public Projects and Case Studies section.
- Never invent client results, capabilities, certifications, guarantees or commercial commitments. Get owner approval before publishing commercial guarantees or confidential project information.

## Git
- Work on feature branches. Never push to `main`, force-push, or rewrite shared history. Commit or push only when asked.
- Stay within the requested scope: no unrelated refactoring, formatting sweeps or file moves.

## Local development (permitted)
- Within an authorized task, agents may run local development and validation on disposable local infrastructure: Django management commands (`check`, `test`, `makemigrations --check`, `compilemessages`), Docker Compose services, and frontend builds.
- Local database access is limited to approved, isolated, disposable databases. Never use production credentials or production data in them unless explicitly authorized.
- Do not build or start Docker images until the build-context exclusions described in `README.md` are in place and verified.

## Security and prohibited actions
Agents must never:
- Read `.env` or any other secret-bearing file, or print, log or commit credentials, tokens or keys.
- Deploy, or access production servers, production databases, any other unauthorized environment, or external analytics accounts.
- Publish Wagtail content in production, push to `main`, or rewrite applied migrations.
- Modify MVP applications outside the approved scope, or refactor unrelated code.

## Validation (proportional to the change)
- Models: `makemigrations --check --dry-run` for the affected app, review the migration, and add or update tests.
- Templates: render the affected pages in both EN (`/…`) and ES (`/es/…`).
- Tailwind: rebuild and confirm the `tailwind.min.css` diff contains the expected classes.
- Translations: update and compile the gettext catalog, or check the Wagtail locale/translation relationship.
- SEO: inspect the rendered title, meta description, canonical, `hreflang` and sitemap output.
- Analytics: confirm the `dataLayer` event name and payload for the affected elements.
- Python logic: `python manage.py test` for the affected apps and `python manage.py check`.
- Documentation-only changes: check paths and commands against the repository. No runtime checks needed.
- If a check cannot be run (for example because of a clean-checkout blocker listed in `README.md`), say so explicitly. Never imply that it passed.

## Definition of done
The change stays within the approved scope, the applicable validations above pass or are explicitly reported as not run, no secrets are exposed, existing URLs, SEO, translations and analytics are preserved, and the diff has been reviewed with a summary of every changed file.
