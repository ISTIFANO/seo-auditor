from seo_auditor.urls import is_crawlable, normalize, resolve, same_site


def test_normalize_drops_fragment_and_trailing_slash():
    assert normalize("https://Example.com/Path/#frag") == "https://example.com/Path"
    assert normalize("https://example.com/") == "https://example.com/"


def test_normalize_strips_default_ports():
    assert normalize("https://example.com:443/a") == "https://example.com/a"
    assert normalize("http://example.com:80/a") == "http://example.com/a"


def test_same_site_ignores_www():
    assert same_site("https://www.example.com/a", "https://example.com")
    assert not same_site("https://other.com/a", "https://example.com")


def test_is_crawlable_rejects_non_http():
    assert not is_crawlable("mailto:me@example.com")
    assert not is_crawlable("tel:+123")
    assert not is_crawlable("#section")
    assert is_crawlable("/page")
    assert is_crawlable("https://example.com/page")


def test_resolve_makes_absolute():
    assert resolve("https://example.com/dir/", "page") == "https://example.com/dir/page"
    assert resolve("https://example.com/dir/", "../x") == "https://example.com/x"
    assert resolve("https://example.com/", "mailto:x@y.com") is None
