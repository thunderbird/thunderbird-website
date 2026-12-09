"""
Integration tests for Thunderbird websites.

These tests verify Apache virtual hosts, redirects, and content serving.
They require Apache to be running on localhost:80.

Run with: pytest tests/test_sites.py -v
"""
import os
import pytest
import requests

BASE_URL = os.environ.get("SITE_URL", "http://localhost")


def apache_running() -> bool:
    """Check if Apache is running and responding."""
    try:
        requests.get(BASE_URL, timeout=2)
        return True
    except requests.exceptions.RequestException:
        return False


# Skip all tests in this module if Apache is not running
pytestmark = pytest.mark.skipif(
    not apache_running(),
    reason="Apache not running"
)


def get(path: str, host: str, accept_language: str = "en-US") -> requests.Response:
    """Make a GET request with a specific Host header, without following redirects.

    Includes X-Forwarded-Proto: https to simulate being behind a load balancer,
    which triggers Apache's SetEnvIf to set HTTPS=on.
    """
    return requests.get(
        f"{BASE_URL}{path}",
        headers={
            "Host": host,
            "Accept-Language": accept_language,
            "X-Forwarded-Proto": "https",
        },
        allow_redirects=False
    )


# (host, path, expected_status, expected_location_contains)
# expected_location_contains can be None for 200 responses
TEST_CASES = [
    # www.thunderbird.net - 200 responses
    ("www.thunderbird.net", "/en-US/", 200, None),
    ("www.thunderbird.net", "/ia/download/beta/", 200, None),

    # www.thunderbird.net - redirects
    ("www.thunderbird.net", "/media/caldata/CroatiaHolidays.ics", 302, "/media/caldata/autogen/CroatiaHolidays.ics"),
    ("www.thunderbird.net", "/ja-JP-mac/", 302, "/ja/"),
    ("www.thunderbird.net", "/get-involved/", 302, "/participate/"),
    ("www.thunderbird.net", "/bn-BD/", 302, "/bn/"),
    ("www.thunderbird.net", "/bn/donate/?utm_source=test", 302, "/en-US/donate/?utm_source=test"),
    ("www.thunderbird.net", "/thunderbird/system-requirements/", 302, "/system-requirements/"),
    ("www.thunderbird.net", "/thunderbird/notes/", 302, "/notes/"),
    ("www.thunderbird.net", "/features/", 302, "www.thunderbird.net/"),

    # start.thunderbird.net
    ("start.thunderbird.net", "/", 302, "/en-US/release/"),
    ("start.thunderbird.net", "/ja-JP-mac/", 302, "/ja/"),
    ("start.thunderbird.net", "/en-ZA/release/", 302, "/en-US/release/"),

    # updates.thunderbird.net
    ("updates.thunderbird.net", "/en-US/thunderbird/128.0/dec24/", 200, None),
    ("updates.thunderbird.net", "/thunderbird/128.0/dec24/", 302, "/en-US/thunderbird/128.0/dec24/"),
    ("updates.thunderbird.net", "/ja-JP-mac/thunderbird/128.0/dec24/", 302, "/ja/thunderbird/128.0/dec24/"),

    # autoconfig.thunderbird.net
    ("autoconfig.thunderbird.net", "/v1.1/gmail.com", 200, None),
    ("autoconfig.thunderbird.net", "/autoconfig/test.com", 301, "/test.com"),

    # stats.thunderbird.net
    ("stats.thunderbird.net", "/", 200, None),

    # live.thunderbird.net - external redirects
    ("live.thunderbird.net", "/thunderbird/releasenotes/?locale=en-US&version=128.0&channel=release", 302, "www.thunderbird.net/en-US/thunderbird/128.0/releasenotes/"),
    ("live.thunderbird.net", "/thunderbird/start/?locale=en-US&version=130.0&channel=release", 302, "start.thunderbird.net/en-US/monthly/"),
    ("live.thunderbird.net", "/thunderbird/whatsnew/?locale=en-US&version=128.0.1&channel=release", 302, "www.thunderbird.net/en-US/thunderbird/128.0/whatsnew/"),
    ("live.thunderbird.net", "/autoconfig/gmail.com", 302, "autoconfig.thunderbird.net/gmail.com"),
    ("live.thunderbird.net", "/services.addons/test", 302, "services.addons.thunderbird.net/test"),

    # tb.pro
    ("tb.pro", "/ja-JP-mac/", 302, "/ja/"),
    ("tb.pro", "/", 302, "/en-US/"),
    ("tb.pro", "/appointment", 302, "/en-US/appointment"),
    ("tb.pro", "/send", 302, "/en-US/send"),
    ("tb.pro", "/thundermail", 302, "/en-US/thundermail"),
    ("tb.pro", "/en-US/thundermail", 302, "/en-US/"),
    ("tb.pro", "/fr/thundermail", 302, "/fr/"),
    ("tb.pro", "/fr/terms", 302, "/en-US/terms"),
    ("tb.pro", "/fr/terms/", 302, "/en-US/terms"),
    ("tb.pro", "/it/privacy/", 302, "/en-US/privacy"),
    ("tb.pro", "/es-ES/send/?ref=test", 200, None),
    ("tb.pro", "/es-MX/send/?ref=test", 200, None),
    ("tb.pro", "/es-AR/send/?ref=test", 302, "/en-US/send/?ref=test"),
    ("tb.pro", "/hi-IN/send/?ref=test", 302, "/en-US/send/?ref=test"),
    ("tb.pro", "/waitlist", 302, "/en-US/waitlist"),

    # thundermail.com - redirects to tb.pro, keeping the path and query string
    ("thundermail.com", "/", 302, "https://tb.pro/"),
    ("thundermail.com", "/waitlist", 302, "https://tb.pro/waitlist"),
    ("thundermail.com", "/appointment", 302, "https://tb.pro/appointment"),
    ("thundermail.com", "/waitlist?utm_source=test", 302, "https://tb.pro/waitlist?utm_source=test"),
    ("www.thundermail.com", "/send", 302, "https://tb.pro/send"),
    ("thundermail.com", "/.well-known/mta-sts.txt", 302, "mail.thundermail.com/.well-known/mta-sts.txt"),

    # support.thunderbird.net - generic url formatter redirect (issue #1135)
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/quarantined-domains", 302, "support.mozilla.org/kb/quarantined-domains"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/experiment-add-on-support", 302, "support.mozilla.org/kb/experiment-add-on-support"),

    # support.thunderbird.net - custom slug overrides take precedence
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/extension-permissions", 302, "support.mozilla.org/kb/permission-request-messages-thunderbird-extensions"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/cant-remove-addon", 302, "support.mozilla.org/kb/policies-extensions-locked"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/addons-help", 302, "support.mozilla.org/kb/thunderbird-add-ons-frequently-asked-questions"),
]


@pytest.mark.parametrize("host,path,expected_status,expected_location", TEST_CASES)
def test_endpoint(host: str, path: str, expected_status: int, expected_location: str | None):
    """Verify endpoint returns expected status and redirect location."""
    response = get(path, host)
    assert response.status_code == expected_status, f"Expected {expected_status}, got {response.status_code}"

    if expected_location:
        location = response.headers.get("Location", "")
        assert expected_location in location, f"Expected '{expected_location}' in Location header, got '{location}'"


# Filter to only redirect test cases for HTTPS scheme verification
REDIRECT_CASES = [
    case for case in TEST_CASES
    if case[2] in {301, 302}
]


@pytest.mark.parametrize("host,path,expected_status,expected_location", REDIRECT_CASES)
def test_redirects_use_https(host: str, path: str, expected_status: int, expected_location: str | None):
    """
    Verify redirects use https:// scheme, not http://.

    This tests the fix for SSL termination at the load balancer.
    See: https://httpd.apache.org/docs/2.4/mod/core.html#servername
    """
    response = get(path, host)
    location = response.headers.get("Location", "")
    assert not location.startswith("http://"), f"Redirect uses http:// instead of https://: {location}"


# Locale detection tests - verify Accept-Language header is respected
LOCALE_TESTS = [
    ("www.thunderbird.net", "/", "en-US", "/en-US/"),
    ("www.thunderbird.net", "/", "fr", "/fr/"),
    ("www.thunderbird.net", "/", "ia", "/ia/"),
    ("www.thunderbird.net", "/", "ja", "/ja/"),
    ("tb.pro", "/waitlist", "en-US", "/en-US/waitlist"),
    ("tb.pro", "/waitlist?email=test%40example.com", "fr", "/fr/waitlist?email=test%40example.com"),
    ("tb.pro", "/waitlist", "ja", "/ja/waitlist"),
    ("tb.pro", "/technical", "de-AT", "/de/technical"),
    ("stage.tb.pro", "/appointment", "es, it;q=0.8", "/es-ES/appointment"),
    ("tb.pro", "/send", "es", "/es-ES/send"),
    ("tb.pro", "/send", "es-MX, es;q=0.9", "/es-MX/send"),
    ("tb.pro", "/send", "ro, bg;q=0.8", "/bg/send"),
    ("tb.pro", "/send", "pl", "/en-US/send"),
    ("tb.pro", "/privacy", "en-US", "/en-US/privacy"),
    ("tb.pro", "/privacy", "fr", "/en-US/privacy"),
    ("tb.pro", "/privacy", "ja", "/en-US/privacy"),
    ("tb.pro", "/terms", "en-US", "/en-US/terms"),
    ("tb.pro", "/terms", "fr", "/en-US/terms"),
    ("tb.pro", "/terms", "ja", "/en-US/terms"),
    ("tb.pro", "/technical", "en-US", "/en-US/technical"),
    ("tb.pro", "/technical", "fr", "/en-US/technical"),
    ("tb.pro", "/technical", "ja", "/en-US/technical"),

    # support.thunderbird.net - redirect is locale-agnostic regardless of Accept-Language (issue #1135)
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/quarantined-domains", "en-US", "support.mozilla.org/kb/quarantined-domains"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/quarantined-domains", "de", "support.mozilla.org/kb/quarantined-domains"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/quarantined-domains", "fr", "support.mozilla.org/kb/quarantined-domains"),
    ("support.thunderbird.net", "/thunderbird/147.0.2/Linux/en-US/quarantined-domains", "ja", "support.mozilla.org/kb/quarantined-domains"),
]


@pytest.mark.parametrize("host,path,lang,expected_location", LOCALE_TESTS)
def test_locale_detection(host: str, path: str, lang: str, expected_location: str):
    """Verify Accept-Language header triggers correct locale redirect."""
    response = get(path, host, accept_language=lang)
    assert response.status_code == 302
    location = response.headers.get("Location", "")
    assert expected_location in location, f"Expected '{expected_location}' in Location for lang={lang}, got '{location}'"


MIME_TYPE_TESTS = [
    ("/media/img/thunderbird/base/about/privacy.avif", "image/avif"),
    ("/media/img/thunderbird/base/about/privacy.webp", "image/webp"),
    ("/media/img/thunderbird/base/about/privacy.jxl", "image/jxl"),
]


@pytest.mark.parametrize("path,expected_type", MIME_TYPE_TESTS)
def test_mime_types(path: str, expected_type: str):
    """Verify Apache serves images with correct Content-Type headers."""
    response = get(path, "www.thunderbird.net")
    if response.status_code == 404:
        pytest.skip(f"File not found: {path}")
    assert response.status_code == 200, f"GET {path} returned {response.status_code}"
    content_type = response.headers.get("Content-Type", "")
    assert content_type.startswith(expected_type), f"Expected '{expected_type}' for {path}, got '{content_type}'"

