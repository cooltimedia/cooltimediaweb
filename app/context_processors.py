"""Template context processors for Cooltimedia."""

import re

from django.conf import settings
from django.http.request import split_domain_port, validate_host


GTM_ID_PATTERN = re.compile(r"^GTM-[A-Z0-9]+$")


def _is_enabled_flag(value):
    """Accept a bool or the usual string spellings of true."""

    if isinstance(value, bool):
        return value

    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def _request_domain(request):
    """Return the request domain without port, or "" if it is not readable."""

    try:
        host = request.get_host()
    except Exception:  # DisallowedHost: never break rendering for analytics.
        return ""

    domain, _port = split_domain_port(host)

    return domain


def analytics_enabled(request):
    """Decide whether the Google Tag Manager container may load.

    Every condition must hold (explicit configuration, never inferred from
    DEBUG):

    1. ``ANALYTICS_ENABLED`` is true for this environment (default False;
       ``app.settings.production`` enables it).
    2. ``GTM_CONTAINER_ID`` has the documented ``GTM-XXXX`` format (default
       empty; only ``app.settings.production`` sets the production container).
    3. The request domain is in ``ANALYTICS_ALLOWED_HOSTS``. Local hosts,
       staging domains, direct IP access and the test client ("testserver")
       are therefore never tracked unless explicitly listed.
    4. The request is not a Wagtail preview.
    5. The path is not in ``ANALYTICS_EXCLUDED_PATH_PREFIXES``.
    """

    if request is None:
        return False

    if not _is_enabled_flag(getattr(settings, "ANALYTICS_ENABLED", False)):
        return False

    container_id = getattr(settings, "GTM_CONTAINER_ID", "") or ""

    # The ID is rendered inside a script: accept only the documented format.
    if not GTM_ID_PATTERN.match(container_id):
        return False

    allowed_hosts = [
        host.strip().lower()
        for host in getattr(settings, "ANALYTICS_ALLOWED_HOSTS", ())
        if host and host.strip() and host.strip() != "*"  # no wildcard-all
    ]
    domain = _request_domain(request)

    if not domain or not validate_host(domain, allowed_hosts):
        return False

    if getattr(request, "is_preview", False) or getattr(
        request, "in_preview_panel", False
    ):
        return False

    excluded_prefixes = tuple(
        getattr(settings, "ANALYTICS_EXCLUDED_PATH_PREFIXES", ())
    )

    if excluded_prefixes and request.path.startswith(excluded_prefixes):
        return False

    return True


def analytics(request):
    """Expose the GTM container ID only when tracking is allowed."""

    if analytics_enabled(request):
        return {"analytics_gtm_id": settings.GTM_CONTAINER_ID}

    return {"analytics_gtm_id": ""}
