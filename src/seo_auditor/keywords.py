"""Inferred keyword analysis from on-page signals only — fully offline.

IMPORTANT: these are INFERRED / TARGET keywords derived from each page's own
HTML (title, headings, URL, body, etc.). They are NOT actual Google ranking
keywords and must never be presented as such.
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from urllib.parse import urlparse

from .models import Page

# ── Stopwords (English + French) ─────────────────────────────────────────────
_STOP = set(
    """a about above after again against all am an and any are aren't as at be
    because been before being below between both but by can cannot could couldn't
    did didn't do does doesn't doing don't down during each few for from further
    had hadn't has hasn't have haven't having he he'd he'll he's her here here's
    hers herself him himself his how how's i i'd i'll i'm i've if in into is isn't
    it it's its itself let's me more most mustn't my myself no nor not of off on
    once only or other ought our ours ourselves out over own same shan't she she'd
    she'll she's should shouldn't so some such than that that's the their theirs
    them themselves then there there's these they they'd they'll they're they've
    this those through to too under until up very was wasn't we we'd we'll we're
    we've were weren't what what's when when's where where's which while who who's
    whom why why's with won't would wouldn't you you'd you'll you're you've your
    yours yourself yourselves will just get got also new use used using one two
    three may many much via per etc
    au aux avec ce ces dans de des du elle en et eux il je la le les leur lui ma
    mais me meme mes moi mon ne nos notre nous on ou par pas pour qu que qui sa se
    ses son sur ta te tes toi ton tu un une vos votre vous c d j l m n s t y est
    cette plus sans sous tout tous comme donc alors alor chez""".split()
)

_WORD_RE = re.compile(r"[a-zà-öø-ÿ][a-zà-öø-ÿ0-9'\-]+", re.IGNORECASE)


def tokenize(text: str | None) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text or "")]


def content_tokens(text: str | None) -> list[str]:
    return [w for w in tokenize(text) if len(w) >= 3 and w not in _STOP]


_SUFFIXES = (
    "ization", "isation", "izations", "ations", "ation", "ements", "ement",
    "ingly", "edly", "ings", "ing", "ies", "ied", "ness", "ments", "ment",
    "tions", "sions", "ity", "ous", "ive", "ize", "ise", "ers", "er", "ed",
    "es", "ly", "al", "e", "s",
)


def stem(word: str) -> str:
    """Light suffix stripper — groups variations (audit/audits/auditing)."""
    if len(word) <= 4:
        return word
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[: -len(suf)]
    return word


def stem_phrase(phrase: str) -> str:
    return " ".join(stem(w) for w in phrase.split())


def ngrams(tokens: list[str], n: int) -> list[str]:
    return [" ".join(tokens[i : i + n]) for i in range(len(tokens) - n + 1)]


def _slug_tokens(url: str) -> list[str]:
    path = urlparse(url).path
    words = re.split(r"[^a-zA-Z0-9]+", path)
    return [w.lower() for w in words if len(w) >= 3 and w.lower() not in _STOP]


def _wrap(tokens: list[str]) -> str:
    return " " + " ".join(tokens) + " "


# ── Main entry point ─────────────────────────────────────────────────────────
def analyze_keywords(
    pages: list[Page],
    *,
    top_site: int = 50,
    top_page: int = 10,
    min_focus_score: float = 5.0,
    stuffing_pct: float = 5.0,
    thin_words: int = 200,
) -> dict:
    docs = [p for p in pages if p.ok and p.is_html]
    if not docs:
        return {"pages": [], "site_index": [], "cannibalization": [],
                "summary": {"pages_analyzed": 0, "unique_keywords": 0, "cannibalized_keywords": 0}}

    # Per-document token bundles.
    bundles = []
    df: Counter = Counter()
    for p in docs:
        body = content_tokens(p.body_text)
        b = {
            "page": p,
            "title": content_tokens(p.title),
            "h1": content_tokens(" ".join(p.h1_texts)),
            "headings": content_tokens(" ".join(p.h2_texts + p.h3_texts)),
            "slug": _slug_tokens(p.url),
            "first": content_tokens(p.first_paragraph),
            "body": body,
            "body_str": _wrap(body),
            "total": len(body),
        }
        terms = set(stem(t) for t in body) | {stem_phrase(g) for g in ngrams(body, 2)}
        for t in terms:
            df[t] += 1
        bundles.append(b)

    n_docs = len(docs)
    idf = {t: math.log((n_docs + 1) / (c + 1)) + 1 for t, c in df.items()}

    page_results = []
    site = defaultdict(lambda: {"pages": set(), "densities": [], "tfidf": 0.0, "surface": Counter()})

    for b in bundles:
        res = _analyze_page(b, idf, top_page, min_focus_score, stuffing_pct, thin_words)
        page_results.append(res)
        for kw in res["_index_terms"]:
            key = stem_phrase(kw["keyword"])
            entry = site[key]
            entry["pages"].add(b["page"].url)
            entry["densities"].append(kw["density"])
            entry["tfidf"] += kw["tfidf"]
            entry["surface"][kw["keyword"]] += 1
        del res["_index_terms"]

    # Site-wide keyword index.
    site_index = []
    for key, e in site.items():
        surface = e["surface"].most_common()
        site_index.append({
            "keyword": surface[0][0],
            "pages": len(e["pages"]),
            "page_urls": sorted(e["pages"])[:25],
            "avg_density": round(sum(e["densities"]) / len(e["densities"]), 2),
            "tfidf": round(e["tfidf"], 3),
            "variations": [s for s, _ in surface[1:5]],
        })
    site_index.sort(key=lambda x: (x["pages"], x["tfidf"]), reverse=True)
    site_index = site_index[:top_site]

    cannibalization = _cannibalization(page_results)

    return {
        "disclaimer": "Inferred / target keywords from on-page SEO signals only — "
                      "NOT actual search-engine ranking data.",
        "pages": page_results,
        "site_index": site_index,
        "cannibalization": cannibalization,
        "summary": {
            "pages_analyzed": n_docs,
            "unique_keywords": len(site),
            "cannibalized_keywords": len(cannibalization),
        },
    }


def _density(phrase: str, body_str: str, total: int) -> float:
    if total <= 0:
        return 0.0
    occ = body_str.count(" " + phrase + " ")
    return round(occ * len(phrase.split()) * 100 / total, 2)


def _analyze_page(b, idf, top_page, min_focus_score, stuffing_pct, thin_words) -> dict:
    p = b["page"]
    title_j, h1_j, slug_j = _wrap(b["title"]), _wrap(b["h1"]), _wrap(b["slug"])
    first_j, head_j, body_j = _wrap(b["first"]), _wrap(b["headings"]), b["body_str"]

    # Candidate phrases from strong signals + top body grams.
    cand: set[str] = set()
    for src in (b["title"], b["h1"], b["headings"], b["first"], b["slug"]):
        for n in (1, 2, 3):
            cand.update(ngrams(src, n))
    body_grams = Counter()
    for n in (1, 2):
        body_grams.update(ngrams(b["body"], n))
    cand.update(g for g, _ in body_grams.most_common(20))
    cand = {c for c in cand if c.strip()}

    scored = []
    for c in cand:
        p_str = " " + c + " "
        score = 0.0
        score += 5 if p_str in title_j else 0
        score += 4 if p_str in h1_j else 0
        score += 4 if p_str in slug_j else 0
        score += 3 if p_str in first_j else 0
        score += 2 if p_str in head_j else 0
        score += min(body_j.count(p_str), 6) * 0.6
        tfidf = (b["body_str"].count(p_str) / max(b["total"], 1)) * idf.get(stem_phrase(c), 1.0)
        score += tfidf * 2
        words = c.split()
        score += 1.2 if len(words) == 2 else (0.6 if len(words) == 3 else 0)
        scored.append((c, round(score, 2), round(tfidf, 4)))

    scored.sort(key=lambda x: x[1], reverse=True)

    focus = None
    focus_conf = 0.0
    if scored and scored[0][1] >= min_focus_score:
        focus = scored[0][0]
        focus_conf = round(min(1.0, scored[0][1] / 14), 2)

    # Top keywords (with density + tfidf) for this page.
    top = []
    index_terms = []
    for c, sc, tf in scored[:top_page]:
        d = _density(c, body_j, b["total"])
        top.append({"keyword": c, "score": sc, "tfidf": tf, "density": d})
        index_terms.append({"keyword": c, "density": d, "tfidf": tf})

    secondary = [t["keyword"] for t in top if t["keyword"] != focus][:6]
    long_tail = [c for c, _, _ in scored if len(c.split()) == 3][:5]

    # ── Issues + score + recommendations ────────────────────────────────────
    issues, recs = [], []
    score = 100
    f_str = (" " + focus + " ") if focus else None

    if not focus:
        issues.append("No clear focus keyword")
        recs.append("Strengthen one primary phrase across the title, H1 and first paragraph.")
        score -= 25
    else:
        if f_str not in title_j:
            issues.append("Focus keyword missing from the title")
            recs.append(f"Add “{focus}” to the <title>.")
            score -= 15
        if f_str not in h1_j:
            issues.append("Focus keyword missing from the H1")
            recs.append(f"Use “{focus}” in the H1.")
            score -= 10
        if f_str not in slug_j:
            issues.append("Focus keyword missing from the URL")
            recs.append(f"Consider including “{focus}” in the URL slug.")
            score -= 8
        if f_str not in first_j:
            issues.append("Focus keyword not in the first paragraph")
            recs.append(f"Mention “{focus}” early in the opening paragraph.")
            score -= 8
        fd = _density(focus, body_j, b["total"])
        if fd > stuffing_pct:
            issues.append(f"Possible keyword stuffing ({fd}% density)")
            recs.append("Reduce repetition of the focus keyword; aim for ~1–3% density.")
            score -= 15

    if p.h1_count > 1:
        issues.append(f"Multiple H1 tags ({p.h1_count})")
        recs.append("Keep a single H1 per page.")
        score -= 6
    if p.h1_count == 0:
        issues.append("Missing H1")
        recs.append("Add one descriptive H1.")
        score -= 6
    if b["total"] < thin_words:
        issues.append(f"Thin content ({b['total']} words)")
        recs.append(f"Expand the content (currently {b['total']} words; aim for 300+).")
        score -= 15

    return {
        "url": p.url,
        "focus_keyword": focus,
        "focus_confidence": focus_conf,
        "focus_stem": stem_phrase(focus) if focus else None,
        "secondary_keywords": secondary,
        "long_tail_keywords": long_tail,
        "word_count": b["total"],
        "seo_score": max(0, min(100, score)),
        "top_keywords": top,
        "issues": issues,
        "recommendations": recs,
        "meta_keywords": p.meta_keywords,
        "_index_terms": index_terms,
    }


def _cannibalization(page_results: list[dict]) -> list[dict]:
    by_focus = defaultdict(list)
    for r in page_results:
        if r["focus_stem"]:
            by_focus[r["focus_stem"]].append(r)

    clusters = []
    for stem_key, group in by_focus.items():
        if len(group) < 2:
            continue
        # Similarity = average pairwise Jaccard of top-keyword sets.
        sets = [set(k["keyword"] for k in g["top_keywords"]) for g in group]
        sims, pairs = 0.0, 0
        for i in range(len(sets)):
            for j in range(i + 1, len(sets)):
                inter = len(sets[i] & sets[j])
                union = len(sets[i] | sets[j]) or 1
                sims += inter / union
                pairs += 1
        similarity = round(sims / pairs, 2) if pairs else 0.0
        primary = max(group, key=lambda g: (g["seo_score"], g["word_count"]))
        clusters.append({
            "keyword": group[0]["focus_keyword"],
            "pages": [g["url"] for g in group],
            "similarity": similarity,
            "primary": primary["url"],
            "reason": "highest SEO score and most content",
        })
    clusters.sort(key=lambda c: (len(c["pages"]), c["similarity"]), reverse=True)
    return clusters
