"""Regression tests for the technical SEO & analytics remediation.

No test sends data to Google: the GTM container is only checked as rendered
HTML, and the dataLayer listener is never executed here (see the browser QA
procedure in docs/strategy/COOLTIMEDIA_TECHNICAL_AUDIT_AND_REMEDIATION.md).
"""

import ast
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

from django.contrib.auth import get_user_model
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import path
from django.utils import translation

from wagtail.models import Locale, Page, Site

from app.context_processors import analytics, analytics_enabled
from blog.models import BlogIndexPage, BlogPage
from home.models import (
    HomePage,
    ServicePage,
    ServicesPage,
    SmartQueueMVPPage,
    SolutionsPage,
)


GTM_ID = "GTM-TEST123"
PUBLIC_HOST = "cooltimedia.com"
CONTACT_LINK = re.compile(
    r"<a\b[^>]*href=\"(?:https://wa\.me/|mailto:|https://calendly\.com/)[^>]*>",
    re.IGNORECASE | re.DOTALL,
)


def contact_links(html):
    """Return the opening tags of every WhatsApp, e-mail and Calendly link."""

    return CONTACT_LINK.findall(html)


# ---------------------------------------------------------------------------
# Analytics loading rules (explicit per-environment flag + domain allow-list)
# ---------------------------------------------------------------------------


@override_settings(
    GTM_CONTAINER_ID=GTM_ID,
    ANALYTICS_ENABLED=True,
    ANALYTICS_ALLOWED_HOSTS=[PUBLIC_HOST],
    ANALYTICS_EXCLUDED_PATH_PREFIXES=("/demo/qflow/public/",),
    ALLOWED_HOSTS=["*"],
)
class AnalyticsContextProcessorTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def request(self, path="/", host=PUBLIC_HOST, **attributes):
        request = self.factory.get(path, HTTP_HOST=host)
        for name, value in attributes.items():
            setattr(request, name, value)
        return request

    def test_enabled_on_allowed_domain(self):
        self.assertEqual(analytics(self.request()), {"analytics_gtm_id": GTM_ID})

    def test_port_is_ignored_for_allowed_domain(self):
        self.assertTrue(analytics_enabled(self.request(host="cooltimedia.com:443")))

    def test_decision_does_not_depend_on_debug(self):
        for debug in (True, False):
            with self.subTest(DEBUG=debug), override_settings(DEBUG=debug):
                self.assertTrue(analytics_enabled(self.request()))
                self.assertFalse(analytics_enabled(self.request(host="localhost")))

    def test_disabled_on_hosts_outside_the_allow_list(self):
        hosts = (
            "localhost:8000",
            "127.0.0.1",
            "0.0.0.0:8000",
            "testserver",  # Django test client
            "35.237.160.207",  # direct IP access
            "www.cooltimedia.com",  # must 301 to the apex in nginx
            "staging.cooltimedia.com",
            "cooltimedia.com.evil.example",
        )
        for host in hosts:
            with self.subTest(host=host):
                self.assertFalse(analytics_enabled(self.request(host=host)))

    def test_wildcard_allow_list_is_ignored(self):
        with override_settings(ANALYTICS_ALLOWED_HOSTS=["*"]):
            self.assertFalse(analytics_enabled(self.request(host="localhost")))

    def test_disabled_in_wagtail_previews(self):
        self.assertFalse(analytics_enabled(self.request(is_preview=True)))
        self.assertFalse(analytics_enabled(self.request(in_preview_panel=True)))

    def test_disabled_on_self_reloading_display(self):
        self.assertFalse(
            analytics_enabled(self.request("/demo/qflow/public/branch/"))
        )

    @override_settings(ANALYTICS_ENABLED=False)
    def test_disabled_flag_wins(self):
        self.assertFalse(analytics_enabled(self.request()))

    @override_settings(ANALYTICS_ENABLED="true")
    def test_flag_accepts_env_string(self):
        self.assertTrue(analytics_enabled(self.request()))

    @override_settings(GTM_CONTAINER_ID="")
    def test_disabled_without_container_id(self):
        self.assertFalse(analytics_enabled(self.request()))

    @override_settings(GTM_CONTAINER_ID="GTM-X');alert(1);//")
    def test_disabled_with_malformed_container_id(self):
        self.assertFalse(analytics_enabled(self.request()))

    @override_settings(ANALYTICS_ALLOWED_HOSTS=["localhost"])
    def test_local_qa_requires_explicit_allow_list(self):
        self.assertTrue(analytics_enabled(self.request(host="localhost:8000")))


class AnalyticsEnvironmentDefaultsTests(SimpleTestCase):
    """Settings defaults keep every environment but production untracked."""

    @staticmethod
    def config_defaults(module_path):
        """Return {setting: default} for config("X", default=...) assignments."""

        tree = ast.parse(Path(module_path).read_text())
        defaults = {}
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Assign)
                and isinstance(node.value, ast.Call)
                and getattr(node.value.func, "id", "") == "config"
            ):
                for keyword in node.value.keywords:
                    if keyword.arg == "default":
                        defaults[node.targets[0].id] = ast.literal_eval(keyword.value)
        return defaults

    def test_base_and_dev_are_disabled_without_container(self):
        base = self.config_defaults("app/settings/base.py")
        dev = self.config_defaults("app/settings/dev.py")

        self.assertIs(base["ANALYTICS_ENABLED"], False)
        self.assertEqual(base["GTM_CONTAINER_ID"], "")
        self.assertEqual(base["ANALYTICS_ALLOWED_HOSTS"], "cooltimedia.com")
        self.assertIs(dev["ANALYTICS_ENABLED"], False)
        self.assertNotIn("GTM_CONTAINER_ID", dev)

    def test_production_enables_production_container(self):
        production = self.config_defaults("app/settings/production.py")

        self.assertIs(production["ANALYTICS_ENABLED"], True)
        self.assertEqual(production["GTM_CONTAINER_ID"], "GTM-MDP4KRH4")

    def test_test_run_settings_never_load_gtm(self):
        """The settings this suite runs with must not produce GTM output."""

        request = RequestFactory().get("/", HTTP_HOST=PUBLIC_HOST)
        self.assertEqual(analytics(request), {"analytics_gtm_id": ""})


@override_settings(
    GTM_CONTAINER_ID=GTM_ID,
    ANALYTICS_ENABLED=True,
    ANALYTICS_ALLOWED_HOSTS=[PUBLIC_HOST],
    ALLOWED_HOSTS=["*"],
)
class AnalyticsRenderingTests(TestCase):
    def test_container_rendered_exactly_once_on_allowed_domain(self):
        html = self.client.get("/search/", HTTP_HOST=PUBLIC_HOST).content.decode()

        self.assertEqual(html.count(f"'dataLayer','{GTM_ID}'"), 1)
        self.assertEqual(html.count("googletagmanager.com/gtm.js"), 1)
        self.assertEqual(html.count(f"ns.html?id={GTM_ID}"), 1)
        self.assertNotIn("GTM-MDP4KRH4", html)

    def test_container_not_rendered_for_test_client_or_local_hosts(self):
        for host in ("testserver", "localhost", "127.0.0.1"):
            with self.subTest(host=host):
                html = self.client.get("/search/", HTTP_HOST=host).content.decode()
                self.assertNotIn("googletagmanager.com", html)

    def test_datalayer_click_listener_is_present_once(self):
        html = self.client.get("/search/", HTTP_HOST=PUBLIC_HOST).content.decode()

        self.assertEqual(html.count('closest("[data-analytics-event]")'), 1)
        self.assertIn('data-analytics-content-type="app"', html)

    def test_listener_only_reads_declared_data_attributes(self):
        """No URL, link target or visible text (e-mail, phone) enters the payload."""

        html = self.client.get("/search/", HTTP_HOST=PUBLIC_HOST).content.decode()
        listener = html[html.index("<!-- Google Tag Manager (DataLayer) -->"):]
        listener = listener[: listener.index("</script>")]

        for forbidden in ("href", "textContent", "innerText", "innerHTML",
                          "window.location", "document.location", "document.URL",
                          "getAttribute", ".value"):
            with self.subTest(forbidden=forbidden):
                self.assertNotIn(forbidden, listener)


# ---------------------------------------------------------------------------
# HTTP responses of non-Wagtail views and error pages (P0)
# ---------------------------------------------------------------------------

SENSITIVE_MARKERS = (
    "Traceback",
    "Exception Value",
    "Request Method:",
    "Using the URLconf",
    "DJANGO_SETTINGS_MODULE",
    "SECRET_KEY",
    "INSTALLED_APPS",
    "site-packages",
    "/app/",
    "sentinel-secret-detail",
)


def failing_view(request):
    raise RuntimeError("sentinel-secret-detail")


# Minimal URLconf used only by ServerErrorPageTests (ROOT_URLCONF override).
urlpatterns = [path("boom/", failing_view)]


@override_settings(DEBUG=False, ALLOWED_HOSTS=["*"])
class ErrorPageAndNonCmsViewTests(TestCase):
    def assert_no_sensitive_details(self, response):
        body = response.content.decode()
        for marker in SENSITIVE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotIn(marker, body)

    def test_unknown_url_returns_404_not_500(self):
        for path in (
            "/zz-does-not-exist/",
            "/es/zz-no-existe/",
            "/wp-login.php",
            "/feed/",
            "/tag/javascript/feed/",
            "/es/servicios/",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 404)
                self.assertContains(
                    response,
                    '<meta name="robots" content="noindex, nofollow, noarchive">',
                    status_code=404,
                )
                self.assertNotContains(response, 'hreflang=', status_code=404)
                self.assert_no_sensitive_details(response)

    def test_404_uses_the_language_of_the_url(self):
        en = self.client.get("/zz-does-not-exist/").content.decode()
        es = self.client.get("/es/zz-no-existe/").content.decode()

        self.assertIn('<html lang="en">', en)
        self.assertIn('<html lang="es">', es)

    def test_missing_trailing_slash_redirects_once(self):
        for path in ("/our-services", "/es/zz-no-existe", "/demo/smart-accounting/login"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], path + "/")

    def test_slashless_unknown_url_ends_in_404_not_500(self):
        response = self.client.get("/zz-does-not-exist", follow=True)

        self.assertEqual(response.redirect_chain, [("/zz-does-not-exist/", 301)])
        self.assertEqual(response.status_code, 404)

    def test_search_renders_with_query_free_canonical(self):
        for path, canonical in (
            ("/search/?query=django", "https://cooltimedia.com/search/"),
            ("/es/search/?query=django", "https://cooltimedia.com/es/search/"),
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f'<link rel="canonical" href="{canonical}">')
                self.assertContains(response, '<meta name="robots" content="noindex, follow">')
                self.assertNotContains(response, "hreflang=")

    def test_smart_accounting_login_renders_and_stays_out_of_index(self):
        for path in ("/demo/smart-accounting/login/", "/es/demo/smart-accounting/login/"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(
                    response.headers["X-Robots-Tag"], "noindex, follow, noarchive"
                )
                self.assertContains(
                    response, '<meta name="robots" content="noindex, follow, noarchive">'
                )
                self.assertContains(
                    response,
                    f'<link rel="canonical" href="https://cooltimedia.com{path}">',
                )

    def test_protected_dashboard_still_requires_login(self):
        response = self.client.get("/demo/smart-accounting/dashboard/")

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response["Location"].startswith("/demo/smart-accounting/login/"))

    def test_500_template_renders_without_request_or_database(self):
        html = render_to_string("500.html")

        self.assertIn("Internal Server Error", html)
        self.assertIn('content="noindex, nofollow, noarchive"', html)


@override_settings(DEBUG=False, ALLOWED_HOSTS=["*"], ROOT_URLCONF="app.test_remediation")
class ServerErrorPageTests(TestCase):
    def test_unhandled_exception_returns_generic_500_page(self):
        self.client.raise_request_exception = False

        response = self.client.get("/boom/")

        self.assertEqual(response.status_code, 500)
        self.assertContains(response, "Internal Server Error", status_code=500)
        self.assertContains(
            response, 'content="noindex, nofollow, noarchive"', status_code=500
        )
        for marker in SENSITIVE_MARKERS:
            with self.subTest(marker=marker):
                self.assertNotContains(response, marker, status_code=500)


@override_settings(ALLOWED_HOSTS=["*"])
class SmartAccountingLoginRedirectTests(TestCase):
    login_url = "/demo/smart-accounting/login/"
    dashboard_url = "/demo/smart-accounting/dashboard/"

    def setUp(self):
        get_user_model().objects.create_user(username="demo", password="demo-pass-123")

    def post_login(self, next_url, password="demo-pass-123", secure=False):
        self.client.logout()
        return self.client.post(
            f"{self.login_url}?next={quote(next_url, safe='')}",
            {"username": "demo", "password": password},
            secure=secure,
        )

    def test_external_or_unsafe_next_is_ignored(self):
        for next_url in (
            "https://evil.example/",
            "http://evil.example/demo/smart-accounting/",
            "//evil.example/",
            "///evil.example/",
            "/\\evil.example/",
            "\\\\evil.example/",
            "https:evil.example",
            "javascript:alert(1)",
            "https://testserver.evil.example/",
            "https://evil.example@testserver.evil.example/",
        ):
            with self.subTest(next_url=next_url):
                response = self.post_login(next_url)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], self.dashboard_url)

    def test_internal_next_is_kept(self):
        for next_url in (
            "/demo/smart-accounting/documents/",
            "/es/demo/smart-accounting/documents/",
            "/demo/smart-accounting/documents/?page=2",
            "http://testserver/demo/smart-accounting/documents/",
        ):
            with self.subTest(next_url=next_url):
                response = self.post_login(next_url)
                self.assertEqual(response.status_code, 302)
                self.assertEqual(response["Location"], next_url)

    def test_https_request_rejects_http_next(self):
        response = self.post_login(
            "http://testserver/demo/smart-accounting/documents/", secure=True
        )

        self.assertEqual(response["Location"], self.dashboard_url)

    def test_invalid_credentials_never_redirect(self):
        response = self.post_login("https://evil.example/", password="wrong")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Invalid username or password.")


# ---------------------------------------------------------------------------
# Bilingual pages, SEO metadata, sitemap and contact CTAs
# ---------------------------------------------------------------------------


@override_settings(
    WAGTAILADMIN_BASE_URL="https://cooltimedia.com",
    ALLOWED_HOSTS=["*"],
)
class BilingualSeoAndCtaTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.en = Locale.get_default()
        cls.es, _ = Locale.objects.get_or_create(language_code="es")

        site = Site.objects.get(is_default_site=True)
        cls.home = site.root_page.specific
        cls.assert_home = isinstance(cls.home, HomePage)

        cls.services = cls.home.add_child(
            instance=ServicesPage(title="Our Services", slug="our-services")
        )
        cls.service = cls.services.add_child(
            instance=ServicePage(
                title="Django Development",
                slug="django-development",
                service_type="django",
                hero_title="Custom Django Development",
                search_description="Django services.",
            )
        )
        cls.solutions = cls.home.add_child(
            instance=SolutionsPage(title="Solutions Lab", slug="solutions-lab")
        )
        cls.queue = cls.solutions.add_child(
            instance=SmartQueueMVPPage(title="Smart Queue", slug="queue-management-system")
        )
        cls.blog = cls.home.add_child(instance=BlogIndexPage(title="Blog", slug="blog"))
        cls.post = cls.blog.add_child(
            instance=BlogPage(
                title="Software Ownership & Zero Vendor Lock-in",
                slug="ownership",
                date=date(2026, 10, 1),
                intro="Intro",
                body=[("paragraph", "<p>Body</p>")],
            )
        )
        cls.draft = cls.blog.add_child(
            instance=BlogPage(
                title="Draft post",
                slug="draft-post",
                date=date(2026, 10, 2),
                intro="Draft",
                live=False,
            )
        )

        # Spanish tree: home, services index and service, as translations.
        cls.home_es = cls.home.copy_for_translation(cls.es)
        cls.home_es.save_revision().publish()
        cls.services_es = cls.services.copy_for_translation(cls.es)
        cls.services_es.slug = "nuestros-servicios"
        cls.services_es.save_revision().publish()
        cls.service_es = cls.service.copy_for_translation(cls.es)
        cls.service_es.slug = "desarrollo-con-django"
        cls.service_es.save_revision().publish()

    def get(self, page):
        page = Page.objects.get(pk=page.pk).specific  # fresh url_path
        response = self.client.get(page.url)
        self.assertEqual(response.status_code, 200, page.url)
        return response.content.decode()

    def test_fixture_uses_migrated_home_page(self):
        self.assertTrue(self.assert_home)

    def test_wagtail_pages_render_in_both_languages(self):
        expected = {
            "/": "en",
            "/our-services/": "en",
            "/our-services/django-development/": "en",
            "/blog/": "en",
            "/solutions-lab/": "en",
            "/es/": "es",
            "/es/nuestros-servicios/": "es",
            "/es/nuestros-servicios/desarrollo-con-django/": "es",
        }
        for url, language in expected.items():
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, f'<html lang="{language}">')
                self.assertContains(
                    response, f'<link rel="canonical" href="https://cooltimedia.com{url}">'
                )
                self.assertContains(response, '<meta name="robots" content="index, follow">')

    @override_settings(DEBUG=False)
    def test_slashless_wagtail_urls_redirect_once_in_both_languages(self):
        for path in ("/our-services/django-development", "/es/nuestros-servicios"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 301)
                self.assertEqual(response["Location"], path + "/")

    def test_analytics_attributes_carry_no_personal_data(self):
        attribute = re.compile(r'data-analytics-[a-z-]+="([^"]*)"')
        safe_value = re.compile(r"^[A-Za-z0-9_-]+$")
        for page in (self.home, self.services, self.service, self.solutions, self.queue,
                     self.home_es, self.service_es):
            html = self.get(page)
            values = attribute.findall(html)
            with self.subTest(page=page.url):
                self.assertTrue(values)
                for value in values:
                    self.assertRegex(value, safe_value)
                    self.assertNotIn("@", value)

    def test_canonical_and_reciprocal_hreflang(self):
        en_url = "https://cooltimedia.com/our-services/django-development/"
        es_url = "https://cooltimedia.com/es/nuestros-servicios/desarrollo-con-django/"

        en_html = self.get(self.service)
        es_html = self.get(self.service_es.specific)

        self.assertIn(f'<link rel="canonical" href="{en_url}">', en_html)
        self.assertIn(f'<link rel="canonical" href="{es_url}">', es_html)
        for html in (en_html, es_html):
            self.assertIn(f'hreflang="en" href="{en_url}"', html)
            self.assertIn(f'hreflang="es" href="{es_url}"', html)
        self.assertIn('<html lang="es">', es_html)

    def test_title_escapes_ampersand_once(self):
        html = self.get(self.post)

        self.assertIn(
            "<title>Software Ownership &amp; Zero Vendor Lock-in | Cooltimedia</title>",
            html,
        )
        self.assertNotIn("&amp;amp;", html)

    def test_sitemap_lists_live_pages_in_both_languages_only(self):
        xml = self.client.get("/sitemap.xml").content.decode()

        self.assertIn("<loc>https://", xml)
        self.assertNotIn("<loc>http://", xml)
        self.assertIn("/es/nuestros-servicios/desarrollo-con-django/</loc>", xml)
        self.assertIn("/our-services/django-development/</loc>", xml)
        self.assertNotIn("draft-post", xml)

    def test_every_contact_link_is_tracked(self):
        for page in (self.home, self.services, self.service, self.solutions, self.queue,
                     self.home_es.specific, self.service_es.specific):
            html = self.get(page)
            with self.subTest(page=page.url):
                for tag in contact_links(html):
                    self.assertIn('data-analytics-event="contact_', tag)
                    self.assertIn("data-analytics-location=", tag)

    def test_contact_locations_match_their_section(self):
        service_html = self.get(self.service)
        services_html = self.get(self.services)

        self.assertNotIn('data-analytics-location="home_contact_section"', service_html)
        self.assertNotIn('data-analytics-location="home_contact_section"', services_html)
        self.assertIn('data-analytics-service="django"', service_html)
        self.assertIn('data-analytics-content-type="service"', service_html)

    def test_lab_calendly_links_identify_their_solution(self):
        solutions_html = self.get(self.solutions)
        queue_html = self.get(self.queue)

        self.assertNotIn('data-analytics-solution="analytics-solution"', solutions_html)
        self.assertIn('data-analytics-solution="solutions_lab"', solutions_html)
        self.assertIn('data-analytics-solution="smart_queue_mvp"', queue_html)
        self.assertIn('data-analytics-content-type="lab_demo"', queue_html)

    def test_prism_only_loads_with_code_blocks(self):
        html = self.get(self.post)

        self.assertNotIn("prism", html)


class ArticleImageLoadingTests(TestCase):
    """The opening image is eager (LCP); later images are lazy and sized."""

    def setUp(self):
        import shutil
        import tempfile

        from wagtail.images import get_image_model
        from wagtail.images.tests.utils import get_test_image_file

        media_root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media_root, ignore_errors=True)
        settings_override = override_settings(
            MEDIA_ROOT=media_root, ALLOWED_HOSTS=["*"]
        )
        settings_override.enable()
        self.addCleanup(settings_override.disable)

        image = get_image_model().objects.create(
            title="Diagram", file=get_test_image_file()
        )
        home = Site.objects.get(is_default_site=True).root_page
        blog = home.add_child(instance=BlogIndexPage(title="Blog", slug="blog"))
        self.post = blog.add_child(
            instance=BlogPage(
                title="Images",
                slug="images",
                date=date(2026, 10, 1),
                intro="Intro",
                body=[
                    ("image", image),
                    ("paragraph", "<p>Body</p>"),
                    ("image", image),
                ],
            )
        )

    def test_first_image_eager_and_later_images_lazy(self):
        html = self.client.get(self.post.url).content.decode()
        body_images = re.findall(r"<img\b[^>]*rounded-lg shadow-lg[^>]*>", html, re.DOTALL)

        self.assertEqual(len(body_images), 2)
        self.assertIn('fetchpriority="high"', body_images[0])
        self.assertNotIn('loading="lazy"', body_images[0])
        self.assertIn('loading="lazy"', body_images[1])
        for tag in body_images:
            self.assertRegex(tag, r'width="\d+"')
            self.assertRegex(tag, r'height="\d+"')


class SpanishCatalogTests(SimpleTestCase):
    def test_corrected_and_previously_fuzzy_strings(self):
        with translation.override("es"):
            self.assertEqual(translation.gettext("Explore our"), "Explora nuestro")
            self.assertEqual(
                translation.gettext("A Structured Data Engineering Process"),
                "Un proceso estructurado de ingeniería de datos",
            )
            self.assertNotEqual(
                translation.gettext("Let’s discuss the challenge you need to solve."),
                "Let’s discuss the challenge you need to solve.",
            )
