"""Template helpers describing the current page (analytics, assets)."""

from django import template


register = template.Library()


# Stable analytics identifiers by Wagtail page model. Keep the values stable:
# they are sent to the dataLayer as ``content_type``.
CONTENT_TYPES = {
    "HomePage": "home",
    "ServicesPage": "services_index",
    "ServicePage": "service",
    "BlogIndexPage": "blog_index",
    "BlogPage": "article",
    "SolutionsPage": "lab_index",
    "SmartQueueMVPPage": "lab_demo",
    "SmartAccountingMVPPage": "lab_demo",
    "PrivacyPolicyPage": "legal",
    "TermsServicePage": "legal",
    "ContactPage": "contact",
    "CorporateSocialResponsibility": "csr",
}


@register.simple_tag
def analytics_content_type(page=None):
    """Return the analytics content type for a page ("app" for non-CMS views)."""

    if not hasattr(page, "specific_class"):
        return "app"

    page_class = page.specific_class

    if page_class is None:
        return "other"

    return CONTENT_TYPES.get(page_class.__name__, "other")


@register.filter
def has_block_type(stream_value, block_type):
    """Return True if a StreamField value contains a block of ``block_type``."""

    if not stream_value:
        return False

    return any(
        getattr(block, "block_type", None) == block_type
        for block in stream_value
    )
