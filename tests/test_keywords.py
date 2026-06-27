"""Tests for the inferred keyword analysis engine (offline)."""

from seo_auditor.keywords import analyze_keywords, content_tokens, stem

from .conftest import make_page


def page(url, title, h1, body, first=None):
    return make_page(
        url, title=title, h1_texts=[h1], h2_texts=[], h3_texts=[],
        first_paragraph=first if first is not None else body[:90], body_text=body,
    )


def test_stem_groups_variations():
    assert stem("audits") == "audit"
    assert stem("auditing") == "audit"
    assert stem("audit") == "audit"


def test_content_tokens_drop_stopwords_and_short():
    toks = content_tokens("The SEO audit is on the page")
    assert "seo" in toks and "audit" in toks
    assert "the" not in toks and "is" not in toks and "on" not in toks


def test_focus_keyword_detected():
    body = ("seo audit tool helps you run an seo audit on your website. "
            "our seo audit tool checks titles links alt text and schema. ") * 6
    p = page("https://e.com/seo-audit-tool", "SEO Audit Tool", "SEO Audit Tool", body)
    out = analyze_keywords([p])
    pr = out["pages"][0]
    assert pr["focus_keyword"] is not None
    assert "audit" in pr["focus_keyword"]
    assert 0 <= pr["seo_score"] <= 100
    assert pr["top_keywords"]


def test_thin_content_flagged():
    p = page("https://e.com/x", "Hi there", "Hi there", "just a few short words here")
    out = analyze_keywords([p])
    assert any("Thin content" in i for i in out["pages"][0]["issues"])


def test_cannibalization_detected():
    body = "best running shoes review. running shoes for marathon. best running shoes. " * 8
    p1 = page("https://e.com/a", "Best Running Shoes", "Best Running Shoes", body)
    p2 = page("https://e.com/b", "Best Running Shoes Guide", "Best Running Shoes", body)
    out = analyze_keywords([p1, p2])
    assert out["cannibalization"]
    assert out["cannibalization"][0]["primary"] in ("https://e.com/a", "https://e.com/b")
    assert out["summary"]["cannibalized_keywords"] >= 1


def test_site_index_and_summary():
    body = "seo audit tool. seo audit checks pages. seo audit report. " * 10
    p = page("https://e.com/seo", "SEO Audit", "SEO Audit", body)
    out = analyze_keywords([p])
    assert out["site_index"]
    assert out["summary"]["pages_analyzed"] == 1
    assert "Inferred" in out["disclaimer"]


def test_empty_input_is_safe():
    out = analyze_keywords([])
    assert out["pages"] == [] and out["summary"]["pages_analyzed"] == 0
