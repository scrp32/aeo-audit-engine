import ast
from concurrent.futures import ThreadPoolExecutor, TimeoutError, as_completed
import datetime
import html
import json
import re
import threading
import time
from urllib.parse import quote_plus, urlparse, urlunparse
import xml.etree.ElementTree as ET

from bs4 import BeautifulSoup
from ddgs import DDGS
from fpdf import FPDF
from google import genai
from google.genai import types
import pandas as pd
import requests
import streamlit as st

st.set_page_config(
    page_title="Brand Intelligence & AEO Report",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- NOVASTACKS DARK EXECUTIVE THEME CSS ---
st.markdown(
    """
<style>
.stApp {
    background-color: #0b0f14;
    background-image:
        linear-gradient(to right, rgba(255, 255, 255, 0.025) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(255, 255, 255, 0.025) 1px, transparent 1px);
    background-size: 36px 36px;
    color: #e6edf3;
}
section[data-testid="stSidebar"] {
    background-color: #090c10;
    border-right: 1px solid #1e2631;
}
.section-kicker {
    font-family: monospace;
    font-size: 0.78rem;
    letter-spacing: 0.14em;
    color: #22d3ee;
    text-transform: uppercase;
    margin-bottom: 0.25rem;
}
.hero-brand {
    font-size: 3.1rem;
    font-weight: 800;
    color: #22d3ee;
    line-height: 1.1;
    margin: 0;
    text-align: center;
}
.hero-sub {
    font-size: 2.8rem;
    font-weight: 800;
    color: #f8fafc;
    line-height: 1.15;
    margin: 0 0 0.75rem 0;
    text-align: center;
}
.hero-meta {
    font-family: monospace;
    color: #94a3b8;
    font-size: 0.9rem;
    text-align: center;
    margin-bottom: 1.5rem;
}
.kpi-box {
    text-align: center;
    padding: 0.5rem 1rem;
}
.kpi-val {
    font-size: 2.1rem;
    font-weight: 800;
    color: #f8fafc;
}
.kpi-val-red {
    font-size: 2.1rem;
    font-weight: 800;
    color: #f87171;
}
.kpi-val-cyan {
    font-size: 2.1rem;
    font-weight: 800;
    color: #22d3ee;
}
.kpi-lbl {
    font-family: monospace;
    font-size: 0.78rem;
    color: #64748b;
    margin-top: 0.15rem;
}
.pill-row {
    display: flex;
    flex-wrap: wrap;
    justify-content: center;
    gap: 8px;
    margin-top: 1.2rem;
}
.plat-pill {
    font-family: monospace;
    font-size: 0.76rem;
    padding: 4px 12px;
    border-radius: 6px;
    border: 1px solid rgba(255,255,255,0.12);
}
.subscore-card {
    background: #11161f;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 14px 18px;
    margin-bottom: 12px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}
.sent-card-pos {
    background: rgba(16, 185, 129, 0.08);
    border: 1px solid rgba(16, 185, 129, 0.25);
    border-radius: 10px;
    padding: 20px;
    text-align: center;
}
.sent-card-neg {
    background: rgba(239, 68, 68, 0.08);
    border: 1px solid rgba(239, 68, 68, 0.25);
    border-radius: 10px;
    padding: 20px;
    text-align: center;
}
.sent-card-neu {
    background: rgba(148, 163, 184, 0.08);
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 10px;
    padding: 20px;
    text-align: center;
}
.thread-card {
    background: #11161f;
    border: 1px solid #1e293b;
    border-radius: 10px;
    padding: 16px 18px;
    margin-bottom: 12px;
}
.thread-card:hover {
    border-color: #334155;
}
.thread-title-link {
    font-weight: 700;
    font-size: 0.96rem;
    color: #f8fafc !important;
    text-decoration: none;
    line-height: 1.4;
    display: block;
    margin-bottom: 6px;
}
.thread-title-link:hover {
    color: #22d3ee !important;
    text-decoration: underline;
}
.thread-snippet {
    color: #94a3b8;
    font-size: 0.85rem;
    line-height: 1.5;
    margin-bottom: 10px;
}
.thread-footer {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
}
.draft-reply-box {
    background: #0b0f14;
    border: 1px dashed #334155;
    border-radius: 8px;
    padding: 10px 14px;
    margin-top: 10px;
    color: #cbd5e1;
    font-size: 0.84rem;
    line-height: 1.5;
}
.pressure-box {
    background: rgba(239, 68, 68, 0.07);
    border-left: 4px solid #ef4444;
    border-top: 1px solid rgba(239, 68, 68, 0.22);
    border-right: 1px solid rgba(239, 68, 68, 0.22);
    border-bottom: 1px solid rgba(239, 68, 68, 0.22);
    border-radius: 8px;
    padding: 16px 20px;
    margin-top: 14px;
}
.badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 6px;
    font-family: monospace;
    font-size: 0.74rem;
    font-weight: 600;
}
.report-divider {
    border: 0;
    border-top: 1px solid #1e293b;
    margin: 2.5rem 0;
}
</style>
""",
    unsafe_allow_html=True,
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

MODEL_CANDIDATES = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite",
    "gemini-4-hydrogen",
    "gemini-3.6-flash",
]

CHANNELS = [
    ("Reddit", "site:reddit.com", "#f97316", 60),
    ("Quora", "site:quora.com", "#eab308", 60),
    ("G2", "site:g2.com", "#ef4444", 15),
    ("Web", "", "#38bdf8", 100),
    ("News", "", "#10b981", 50),
    ("X", "site:x.com OR site:twitter.com", "#64748b", 25),
    ("YouTube", "site:youtube.com", "#f43f5e", 25),
    ("Facebook", "site:facebook.com", "#3b82f6", 25),
    ("Instagram", "site:instagram.com", "#a855f7", 25),
]

KNOWN_AUTHORITY_1000 = {
    "nytimes.com": 940,
    "yahoo.com": 930,
    "finance.yahoo.com": 930,
    "forbes.com": 920,
    "bloomberg.com": 915,
    "reuters.com": 910,
    "economictimes.indiatimes.com": 820,
    "brandequity.economictimes.indiatimes.com": 820,
    "indiatimes.com": 780,
    "hindustantimes.com": 760,
    "livemint.com": 750,
    "moneycontrol.com": 745,
    "business-standard.com": 720,
    "gqindia.com": 680,
    "yourstory.com": 670,
    "inc42.com": 660,
    "mensxp.com": 640,
    "prnewswire.com": 640,
    "businesswire.com": 635,
    "wwd.com": 610,
    "vogue.in": 620,
    "vogue.com": 790,
    "reddit.com": 890,
    "quora.com": 850,
    "youtube.com": 960,
    "linkedin.com": 950,
    "instagram.com": 930,
    "facebook.com": 940,
    "x.com": 920,
    "twitter.com": 920,
    "g2.com": 770,
    "trustpilot.com": 760,
    "wikipedia.org": 970,
    "amazon.in": 880,
    "amazon.com": 950,
}

BOT_BLOCK_MARKERS = [
    "just a moment",
    "attention required",
    "access denied",
    "cloudflare",
    "enable javascript",
    "verify you are human",
    "403 forbidden",
]


def canonicalize_url(url: str) -> str:
    """Strips tracking query params/fragments so duplicate SERP URLs for the same thread deduplicate cleanly."""
    try:
        p = urlparse(url.strip())
        clean_path = p.path.rstrip("/")
        return urlunparse((p.scheme.lower(), p.netloc.lower(), clean_path, "", "", ""))
    except Exception:
        return url.strip().lower()


def extract_clean_host(url: str) -> str:
    try:
        host = urlparse(url.strip()).netloc.lower()
        host = host.split(":")[0]
        if host.startswith("www."):
            host = host[4:]
        return host
    except Exception:
        return ""


def host_matches_allowed(url: str, allowed_domains: list[str]) -> bool:
    host = extract_clean_host(url)
    if not host:
        return False
    for d in allowed_domains:
        d_clean = d.lower().removeprefix("www.")
        if host == d_clean or host.endswith("." + d_clean):
            return True
    return False


def clean_serp_title(title: str) -> str:
    t = re.sub(r"\s+", " ", title).strip()
    t = re.sub(r"\s*-\s*Reddit[A-Za-z0-9 _-]+-\s*Reddit.*$", "", t)
    t = re.sub(r"\s*-\s*Quora$", "", t, flags=re.I)
    return t.strip()


def extract_subreddit_or_tag(url: str, fallback: str = "Community") -> str:
    m = re.search(r"reddit\.com/(r/[A-Za-z0-9_]+)", url, flags=re.I)
    if m:
        return m.group(1)
    if "quora.com" in url.lower():
        return "Quora Q&A"
    return fallback


def infer_quick_sentiment(text: str) -> str:
    low = text.lower()
    neg_words = [
        "propaganda", "scam", "fake", "overpriced", "ripoff", "rip-off", "depreciat",
        "worthless", "manipulat", "cartel", "monopoly", "greenwash", "skeptic", "mislead",
        "lab grown is better", "waste of money", "bs", "nonsense", "hypocrisy", "complaint",
    ]
    pos_words = [
        "authentic", "heritage", "real value", "timeless", "sustainable", "ethical",
        "investment", "craftsmanship", "interview", "campaign", "ambassador", "celebrat",
    ]
    neg_hits = sum(1 for w in neg_words if w in low)
    pos_hits = sum(1 for w in pos_words if w in low)
    if neg_hits > pos_hits:
        return "Negative"
    if pos_hits > neg_hits:
        return "Positive"
    return "Neutral"


def estimate_domain_authority_1000(url: str) -> tuple[str, int]:
    netloc = extract_clean_host(url)
    if not netloc:
        return ("unknown", 220)

    if netloc in KNOWN_AUTHORITY_1000:
        return (netloc, KNOWN_AUTHORITY_1000[netloc])

    parts = netloc.split(".")
    root = ".".join(parts[-2:]) if len(parts) >= 2 else netloc
    if root in KNOWN_AUTHORITY_1000:
        return (netloc, KNOWN_AUTHORITY_1000[root])

    score = 260
    if netloc.endswith((".gov", ".gov.in", ".edu", ".ac.in", ".org")):
        score += 180
    elif any(k in netloc for k in ["news", "times", "post", "journal", "tribune", "daily", "magazine", "wire", "spotlight", "equity"]):
        score += 210
    elif any(k in netloc for k in ["blog", "wordpress", "blogspot", "medium", "substack"]):
        score += 70
    if len(parts) > 2:
        score -= 35
    return (netloc, max(120, min(680, score)))


def normalize_url(raw_url: str) -> str:
    raw_url = raw_url.strip()
    md_match = re.match(r"^\[.*?\]\((https?://.*?)\)$", raw_url)
    if md_match:
        raw_url = md_match.group(1).strip()
    if not raw_url.startswith(("http://", "https://")):
        raw_url = "https://" + raw_url
    return raw_url


def humanize_domain_name(domain: str) -> str:
    stem = domain.lower().removeprefix("www.").split(".")[0]
    if "-" in stem:
        return " ".join(w.capitalize() for w in stem.split("-") if w)
    known_splits = {
        "naturaldiamondcouncil": "Natural Diamond Council",
        "naturaldiamonds": "Natural Diamonds",
        "himscience": "H.I.M",
    }
    if stem in known_splits:
        return known_splits[stem]
    return stem.capitalize()


def safe_json_loads(raw_text: str) -> dict:
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1 and end > start:
        cleaned = cleaned[start : end + 1]

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    no_trailing_commas = re.sub(r",\s*([}\]])", r"\1", cleaned)
    try:
        return json.loads(no_trailing_commas)
    except json.JSONDecodeError:
        pass

    try:
        py_ready = re.sub(
            r"\btrue\b",
            "True",
            re.sub(r"\bfalse\b", "False", re.sub(r"\bnull\b", "None", no_trailing_commas)),
        )
        parsed = ast.literal_eval(py_ready)
        if isinstance(parsed, dict):
            return parsed
    except Exception:
        pass

    raise ValueError(f"Model returned invalid JSON. Snippet: {cleaned[:350]}")


def render_donut_svg(score: int, subtitle: str = "Brand Health Score", size: int = 190) -> str:
    radius = 74
    circumference = 2 * 3.14159265 * radius
    pct = max(0, min(100, score)) / 100.0
    offset = circumference * (1 - pct)
    ring_color = "#22d3ee" if score >= 55 else "#f59e0b" if score >= 35 else "#ef4444"
    return (
        f'<div style="display:flex;justify-content:center;align-items:center;margin:1rem 0;">'
        f'<svg width="{size}" height="{size}" viewBox="0 0 180 180">'
        f'<circle cx="90" cy="90" r="{radius}" fill="none" stroke="#1e293b" stroke-width="13" />'
        f'<circle cx="90" cy="90" r="{radius}" fill="none" stroke="{ring_color}" stroke-width="13" '
        f'stroke-dasharray="{circumference:.1f}" stroke-dashoffset="{offset:.1f}" '
        f'stroke-linecap="round" transform="rotate(-90 90 90)" />'
        f'<text x="90" y="88" text-anchor="middle" fill="#f8fafc" font-size="34" font-weight="800" font-family="sans-serif">{score}</text>'
        f'<text x="90" y="110" text-anchor="middle" fill="#94a3b8" font-size="11" font-family="monospace">{subtitle}</text>'
        f'</svg></div>'
    )


def generate_with_resilience(
    client: genai.Client,
    primary_model: str,
    contents: str,
    config: types.GenerateContentConfig,
):
    ordered_models = [primary_model] + [m for m in MODEL_CANDIDATES if m != primary_model]
    errors_seen = []

    for model_id in ordered_models:
        try:
            return client.models.generate_content(
                model=model_id,
                contents=contents,
                config=config,
            )
        except Exception as err:
            err_msg = str(err)
            errors_seen.append(f"{model_id}: {err_msg[:180]}")
            upper = err_msg.upper()
            if any(k in upper for k in ["503", "UNAVAILABLE", "429", "RESOURCE_EXHAUSTED"]):
                time.sleep(3)
                continue
            if "404" in upper or "NOT_FOUND" in upper:
                continue
            raise RuntimeError(f"Gemini API Error on {model_id}: {err_msg}")

    raise RuntimeError(" | ".join(errors_seen))


def crawl_homepage_resilient(url: str) -> dict:
    domain = extract_clean_host(url)
    fallback_brand = humanize_domain_name(domain)

    try:
        resp = requests.get(url, headers=HEADERS, timeout=12)
        if resp.status_code >= 400:
            raise ValueError(f"HTTP {resp.status_code}")
        soup = BeautifulSoup(resp.text, "lxml")
        title = soup.title.string.strip() if soup.title and soup.title.string else ""
        if any(m in title.lower() for m in BOT_BLOCK_MARKERS):
            raise ValueError("Bot challenge page detected")

        og_site_tag = soup.find("meta", attrs={"property": "og:site_name"})
        og_site_name = og_site_tag.get("content", "").strip() if og_site_tag else ""
        meta_tag = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
        meta_desc = meta_tag.get("content", "").strip() if meta_tag else ""
        h1s = [h.get_text(" ", strip=True) for h in soup.find_all("h1")]

        for tag in soup(["script", "style", "noscript", "svg"]):
            tag.decompose()
        text = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))

        return {
            "final_url": resp.url,
            "domain": extract_clean_host(resp.url) or domain,
            "title": title,
            "og_site_name": og_site_name,
            "meta_description": meta_desc,
            "h1s": h1s[:4],
            "excerpt": text[:1600],
            "crawl_blocked": False,
            "fallback_brand": fallback_brand,
        }
    except Exception as e:
        return {
            "final_url": url,
            "domain": domain,
            "title": "",
            "og_site_name": "",
            "meta_description": "",
            "h1s": [],
            "excerpt": "",
            "crawl_blocked": True,
            "crawl_note": str(e),
            "fallback_brand": fallback_brand,
        }


def resolve_brand_queries_via_llm(
    client: genai.Client,
    model_name: str,
    crawl_data: dict,
    market: str,
    brand_override: str,
) -> dict:
    prompt = f"""
Identify the brand and a multi-angle set of search queries for a high-volume Brand Intelligence & AEO audit.
URL: {crawl_data['final_url']} | Domain: {crawl_data['domain']} | Market: {market}
User Brand Override: {brand_override}
Page Title: {crawl_data['title']} | OG Site: {crawl_data['og_site_name']} | Meta: {crawl_data['meta_description']}
Crawl Blocked by WAF: {crawl_data['crawl_blocked']}

Return strict JSON:
{{
  "brand_name": "Clean official brand name (use User Brand Override if provided; otherwise infer accurately from domain/title, e.g. Natural Diamond Council for naturaldiamondcouncil.com, or H.I.M for himscience.com)",
  "category": "concise 2-3 word category (e.g. natural diamonds, men's grooming, B2B payroll software)",
  "is_b2b_software": true or false,
  "brand_aliases": [
    "official brand name",
    "consumer-facing sub-brand, campaign name, or acronym if applicable (e.g. Only Natural Diamonds)"
  ],
  "forum_debate_queries": [
    "short query 1 (2-4 words, e.g. natural diamonds vs lab grown)",
    "short query 2 (2-4 words, e.g. are natural diamonds worth it)",
    "short query 3 (2-4 words, e.g. natural diamond resale value)",
    "short query 4 (2-4 words, e.g. natural diamond council)"
  ],
  "relevance_keywords": ["4-6 lowercase keywords that confirm an article/thread is actually about this brand or its exact industry"]
}}
"""
    try:
        resp = generate_with_resilience(
            client=client,
            primary_model=model_name,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json", temperature=0.1),
        )
        data = safe_json_loads(resp.text)
        if brand_override.strip():
            data["brand_name"] = brand_override.strip()
        return data
    except Exception:
        b = brand_override.strip() or crawl_data["fallback_brand"]
        return {
            "brand_name": b,
            "category": b,
            "is_b2b_software": False,
            "brand_aliases": [b, crawl_data["domain"]],
            "forum_debate_queries": [b, f"{b} review", f"{b} worth it"],
            "relevance_keywords": [w.lower() for w in b.split() if len(w) >= 3] + [crawl_data["domain"].split(".")[0]],
        }


# --- SEARCH ENGINE PROVIDERS ---
def search_via_serper(
    query: str,
    serper_key: str,
    gl: str = "in",
    num: int = 30,
    page: int = 1,
    search_type: str = "search",
) -> list[dict]:
    endpoint = "[https://google.serper.dev/news](https://google.serper.dev/news)" if search_type == "news" else "[https://google.serper.dev/search](https://google.serper.dev/search)"
    payload = {"q": query, "gl": gl, "num": min(num, 100)}
    if page > 1:
        payload["page"] = page
    resp = requests.post(
        endpoint,
        headers={"X-API-KEY": serper_key, "Content-Type": "application/json"},
        json=payload,
        timeout=10,
    )
    resp.raise_for_status()
    data = resp.json()
    items = data.get("news", []) if search_type == "news" else data.get("organic", [])
    return [
        {
            "title": it.get("title", ""),
            "body": it.get("snippet", ""),
            "href": it.get("link", ""),
            "date": it.get("date", ""),
        }
        for it in items
        if it.get("link")
    ]


def search_via_tavily(query: str, tavily_key: str, max_results: int = 20, include_domains: list[str] | None = None) -> list[dict]:
    payload = {
        "api_key": tavily_key,
        "query": query,
        "search_depth": "basic",
        "max_results": min(max_results, 20),
    }
    if include_domains:
        payload["include_domains"] = include_domains
    resp = requests.post("[https://api.tavily.com/search](https://api.tavily.com/search)", json=payload, timeout=12)
    resp.raise_for_status()
    return [
        {
            "title": it.get("title", ""),
            "body": it.get("content", "")[:240],
            "href": it.get("url", ""),
            "date": "",
        }
        for it in resp.json().get("results", [])
        if it.get("url")
    ]


def search_google_news_rss(query: str, gl: str = "IN", max_res: int = 30) -> list[dict]:
    url = f"[https://news.google.com/rss/search?q=](https://news.google.com/rss/search?q=){quote_plus(query)}&hl=en-{gl}&gl={gl}&ceid={gl}:en"
    try:
        r = requests.get(url, headers=HEADERS, timeout=8)
        if r.status_code != 200:
            return []
        root = ET.fromstring(r.text)
        out = []
        for item in root.findall(".//item")[:max_res]:
            title = item.findtext("title") or ""
            link = item.findtext("link") or ""
            pub_date = item.findtext("pubDate") or ""
            source_el = item.find("source")
            src_url = source_el.attrib.get("url", "") if source_el is not None else ""
            out.append({"title": title, "body": title, "href": src_url or link, "date": pub_date[:16]})
        return out
    except Exception:
        return []


def build_channel_query_bank(
    channel_name: str,
    aliases: list[str],
    cat: str,
    debate_queries: list[str],
    domain_stem: str,
    site_filter: str,
) -> list[tuple[str, bool, str]]:
    """Returns ordered (query, strict_relevance, match_source) tuples tailored per channel."""
    primary = aliases[0]
    variants: list[tuple[str, bool, str]] = []

    for al in aliases[:3]:
        variants.append((f'"{al}" {site_filter}'.strip(), False, "Direct Brand"))
        variants.append((f"{al} {site_filter}".strip(), True, "Brand Broad"))

    if len(domain_stem) >= 6:
        variants.append((f"{domain_stem} {site_filter}".strip(), True, "Domain Mention"))

    if channel_name in ("Reddit", "Quora", "Web"):
        intent_modifiers = [
            f'"{primary}" review',
            f'"{primary}" reviews',
            f'"{primary}" vs',
            f'"{primary}" alternative',
            f"is {primary} worth it",
            f"{primary} experience",
            f"{primary} complaints",
            f"{primary} legit",
            f"{primary} ads",
            f"{primary} {cat}",
        ]
        for q in intent_modifiers:
            variants.append((f"{q} {site_filter}".strip(), True, "Brand Intent"))

        for dq in debate_queries[:4]:
            variants.append((f"{dq} {site_filter}".strip(), True, "Category Debate"))

        if cat and cat.lower() != primary.lower():
            variants.append((f"{cat} recommendations {site_filter}".strip(), True, "Category Recs"))
            variants.append((f"best {cat} {site_filter}".strip(), True, "Category Best"))

    seen_q = set()
    deduped = []
    for q, strict, src in variants:
        q_norm = q.lower()
        if q_norm not in seen_q:
            seen_q.add(q_norm)
            deduped.append((q, strict, src))
    return deduped


def collect_live_mentions_novastacks_scale(
    brand_meta: dict,
    domain: str,
    market: str,
    serper_key: str = "",
    tavily_key: str = "",
) -> tuple[dict, dict]:
    region_map = {
        "India": ("in-en", "in", "IN"),
        "United States": ("us-en", "us", "US"),
        "United Kingdom": ("uk-en", "gb", "GB"),
        "Singapore": ("sg-en", "sg", "SG"),
        "Australia": ("au-en", "au", "AU"),
        "Global": ("wt-wt", "us", "US"),
    }
    ddg_region, gl_low, gl_up = region_map.get(market, ("wt-wt", "us", "US"))
    evidence = {ch[0]: [] for ch in CHANNELS}
    telemetry = {ch[0]: {"raw": 0, "kept": 0, "queries_run": 0} for ch in CHANNELS}
    seen_urls = set()
    state_lock = threading.Lock()

    has_paid_search = bool(serper_key or tavily_key)
    diag = {
        "engine": (
            "Serper (Parallel Multi-Variant SERP)"
            if serper_key
            else "Tavily (Parallel Search)"
            if tavily_key
            else "Free DDGS + Google RSS (Parallel)"
        ),
        "errors": [],
        "telemetry": telemetry,
    }

    brand_name = brand_meta.get("brand_name", domain)
    aliases = [a.replace('"', "").strip() for a in brand_meta.get("brand_aliases", []) if a.strip()]
    if brand_name not in aliases:
        aliases.insert(0, brand_name)
    debate_queries = [
        re.sub(r'["()]', "", q).strip()
        for q in brand_meta.get("forum_debate_queries", [])
        if q.strip()
    ]
    if not debate_queries:
        debate_queries = [brand_name]

    rel_keywords = [k.lower() for k in brand_meta.get("relevance_keywords", []) if len(k) >= 3]
    domain_stem = domain.split(".")[0].lower()
    clean_brand = brand_name.replace('"', "").strip()
    clean_cat = re.sub(r'["()]', "", brand_meta.get("category", debate_queries[0])).strip()

    domain_matchers = {
        "Reddit": ["reddit.com"],
        "Quora": ["quora.com"],
        "G2": ["g2.com"],
        "X": ["x.com", "twitter.com"],
        "YouTube": ["youtube.com", "youtu.be"],
        "Facebook": ["facebook.com"],
        "Instagram": ["instagram.com"],
    }

    def is_relevant(title: str, snippet: str, url: str, strict: bool = True, exact_brand_only: bool = False) -> bool:
        hay = f"{title} {snippet} {url}".lower()
        if domain.lower() in hay or (len(domain_stem) >= 6 and domain_stem in hay):
            return True
        if any(len(al) >= 5 and al.lower() in hay for al in aliases):
            return True
        if exact_brand_only:
            return False
        if not strict and len(clean_brand) >= 6:
            return True
        if rel_keywords and any(kw in hay for kw in rel_keywords):
            return True
        return False

    def ingest(
        channel_name: str,
        raw_list: list[dict],
        cap: int,
        required_domains: list[str] | None = None,
        exclude_own_domain: bool = False,
        strict_relevance: bool = True,
        exact_brand_only: bool = False,
        match_source: str = "Brand Mention",
    ):
        with state_lock:
            telemetry[channel_name]["raw"] += len(raw_list)
            target_bucket = evidence[channel_name]
            for it in raw_list:
                if len(target_bucket) >= cap:
                    break
                u = it.get("href") or it.get("url") or ""
                if not u:
                    continue
                canon_u = canonicalize_url(u)
                if canon_u in seen_urls:
                    continue
                if required_domains and not host_matches_allowed(u, required_domains):
                    continue
                title_txt = clean_serp_title(it.get("title", ""))
                snip_txt = (it.get("body") or it.get("snippet") or "").strip()[:260]
                if not is_relevant(title_txt, snip_txt, u, strict=strict_relevance, exact_brand_only=exact_brand_only):
                    continue
                dom, da = estimate_domain_authority_1000(u)
                if exclude_own_domain and (dom == domain.lower() or dom.endswith("." + domain.lower())):
                    continue
                seen_urls.add(canon_u)
                tag_label = extract_subreddit_or_tag(u, fallback=match_source)
                sent_label = infer_quick_sentiment(f"{title_txt} {snip_txt}")
                target_bucket.append(
                    {
                        "title": title_txt,
                        "snippet": snip_txt,
                        "url": u,
                        "domain": dom,
                        "authority_1000": da,
                        "tag": tag_label,
                        "sentiment": sent_label,
                        "date": it.get("date", ""),
                    }
                )
            telemetry[channel_name]["kept"] = len(target_bucket)

    def run_web_query(
        query: str,
        max_res: int,
        include_domains: list[str] | None = None,
        gl_override: str | None = None,
        page: int = 1,
    ) -> list[dict]:
        gl_use = gl_override or gl_low
        if serper_key:
            try:
                return search_via_serper(query, serper_key, gl=gl_use, num=max_res, page=page, search_type="search")
            except Exception as e:
                with state_lock:
                    diag["errors"].append(f"Serper: {str(e)[:120]}")

        if tavily_key and page == 1:
            try:
                return search_via_tavily(query, tavily_key, max_results=max_res, include_domains=include_domains)
            except Exception as e:
                with state_lock:
                    diag["errors"].append(f"Tavily: {str(e)[:120]}")

        if page == 1:
            try:
                with DDGS(timeout=8) as ddgs:
                    res = list(ddgs.text(query, region=ddg_region, max_results=max_res))
                    if res:
                        return res
            except Exception as e:
                msg = f"DDGS web: {str(e)[:90]}"
                with state_lock:
                    if msg not in diag["errors"]:
                        diag["errors"].append(msg)
        return []

    max_variants_forum = 14 if has_paid_search else 3
    max_variants_other = 4 if has_paid_search else 1
    max_workers = 8 if has_paid_search else 4

    tasks = []
    for name, site_filter, _, cap in CHANNELS:
        if name == "News":
            continue
        req_doms = domain_matchers.get(name)
        is_g2 = name == "G2"
        is_web = name == "Web"
        limit_q = max_variants_forum if name in ("Reddit", "Quora", "Web") else max_variants_other

        q_bank = build_channel_query_bank(
            channel_name=name,
            aliases=aliases,
            cat=clean_cat,
            debate_queries=debate_queries,
            domain_stem=domain_stem,
            site_filter=site_filter,
        )[:limit_q]

        for idx, (q, strict_flag, src_label) in enumerate(q_bank):
            batch_size = 40 if is_web else 25
            tasks.append((name, cap, req_doms, is_g2, is_web, q, batch_size, gl_low, strict_flag, src_label))
            if name in ("Reddit", "Quora") and gl_low != "us" and idx < 4 and has_paid_search:
                tasks.append((name, cap, req_doms, is_g2, is_web, q, batch_size, "us", strict_flag, f"Global {src_label}"))

    def _exec_task(t):
        name, cap, req_doms, is_g2, is_web, q, batch_size, gl_use, strict_flag, src_label = t
        with state_lock:
            if len(evidence[name]) >= cap:
                return None
            telemetry[name]["queries_run"] += 1
        hits = run_web_query(q, batch_size, include_domains=req_doms, gl_override=gl_use, page=1)
        if hits:
            ingest(
                name,
                hits,
                cap,
                required_domains=req_doms,
                exclude_own_domain=is_web,
                strict_relevance=True if is_g2 else strict_flag,
                exact_brand_only=is_g2,
                match_source=src_label,
            )
        return name

    pool = ThreadPoolExecutor(max_workers=max_workers)
    try:
        futures = [pool.submit(_exec_task, t) for t in tasks]
        try:
            for fut in as_completed(futures, timeout=22):
                try:
                    fut.result(timeout=10)
                except Exception:
                    pass
        except TimeoutError:
            with state_lock:
                diag["errors"].append("Harvest timed out at 22s; proceeding with collected results.")
    finally:
        pool.shutdown(wait=False, cancel_futures=True)

    # 2. News (50 target)
    if serper_key:
        try:
            for al in aliases[:2]:
                if len(evidence["News"]) < 50:
                    telemetry["News"]["queries_run"] += 1
                    ingest("News", search_via_serper(al, serper_key, gl=gl_low, num=35, search_type="news"), 50, strict_relevance=False, match_source="Brand Press")
            if len(evidence["News"]) < 50 and clean_cat.lower() != clean_brand.lower():
                telemetry["News"]["queries_run"] += 1
                ingest("News", search_via_serper(clean_cat, serper_key, gl=gl_low, num=25, search_type="news"), 50, strict_relevance=True, match_source="Category Press")
        except Exception as e:
            diag["errors"].append(f"Serper News: {str(e)[:120]}")
    else:
        telemetry["News"]["queries_run"] += 1
        ingest("News", search_google_news_rss(clean_brand, gl=gl_up, max_res=30), 50, strict_relevance=False)
        if len(evidence["News"]) < 50 and clean_cat.lower() != clean_brand.lower():
            telemetry["News"]["queries_run"] += 1
            ingest("News", search_google_news_rss(clean_cat, gl=gl_up, max_res=25), 50, strict_relevance=True)

    if len(evidence["Web"]) == 0 and not has_paid_search:
        rss_web = search_google_news_rss(f"{clean_brand} OR {clean_cat}", gl=gl_up, max_res=30)
        ingest("Web", rss_web, 40, exclude_own_domain=True, strict_relevance=True)

    return evidence, diag


def run_brand_intelligence_pipeline(
    client: genai.Client,
    model_name: str,
    crawl_data: dict,
    market: str,
    competitors_override: list[str],
    brand_override: str = "",
    serper_key: str = "",
    tavily_key: str = "",
) -> dict:
    brand_meta = resolve_brand_queries_via_llm(client, model_name, crawl_data, market, brand_override)
    brand = brand_meta["brand_name"]

    evidence, search_diag = collect_live_mentions_novastacks_scale(
        brand_meta, crawl_data["domain"], market, serper_key=serper_key, tavily_key=tavily_key
    )

    actual_counts = {ch: len(items) for ch, items in evidence.items()}
    total_harvested = sum(actual_counts.values())
    active_channel_count = sum(1 for v in actual_counts.values() if v > 0)

    web_and_news = evidence.get("Web", []) + evidence.get("News", [])
    avg_da = int(sum(x["authority_1000"] for x in web_and_news) / len(web_and_news)) if web_and_news else 280

    combined_authority_pool = sorted(
        web_and_news,
        key=lambda x: x["authority_1000"],
        reverse=True,
    )[:8]

    digest_for_llm = {
        ch: [
            {
                "title": it["title"][:110],
                "snippet": it["snippet"][:160],
                "url": it["url"],
                "domain": it["domain"],
                "da": it["authority_1000"],
            }
            for it in items[:10]
        ]
        for ch, items in evidence.items()
        if items
    }

    synthesis_prompt = f"""
You are a senior Brand Intelligence & AEO analyst producing an executive report matching Novastacks AI's methodology.
Brand: {brand} | Category: {brand_meta.get('category')} | Domain: {crawl_data['domain']} | Market: {market}
User Competitor Overrides (ONLY use if non-empty; otherwise infer actual category competitors for {brand} in {market}): {competitors_override}
Actual Harvested Mention Counts: {json.dumps(actual_counts)} (Total: {total_harvested}, Active: {active_channel_count}/9)
Average Source Domain Authority: {avg_da}/1000

Live Harvested Evidence Sample:
{json.dumps(digest_for_llm)}

IMPORTANT RULES:
- Output strictly valid RFC 8259 JSON with double-quoted keys and properly escaped internal quotes (avoid unescaped double quotes inside string values; use single quotes inside strings if needed).
- Every headline and URL in "news_cards", "top_authority_sentiments", and "thread_triage" MUST come strictly from the Live Harvested Evidence Sample above.
- Provide 4 to 6 high-priority threads in "thread_triage.priority_threads" with exact URLs, the buyer objection/risk context, and a ready-to-post non-defensive reply draft.
- If User Competitor Overrides is empty, identify 2-3 real direct competitors in {market} for {brand}'s industry.

Return strict JSON:
{{
  "entity": {{
    "brand_name": "{brand}",
    "category": "{brand_meta.get('category')}",
    "is_b2b_software": {str(brand_meta.get('is_b2b_software', False)).lower()},
    "direct_competitors": [
      {{"domain": "competitor1.com", "type": "Branded retail / Direct SaaS / Marketplace", "summary": "1 sentence on how they compete"}}
    ],
    "category_pressure": {{
      "label": "Primary alternative/substitute category creating buyer skepticism",
      "summary": "2 sentences explaining how this alternative drives skeptical threads."
    }}
  }},
  "executive_summary": {{
    "headline": "What People Are Saying: <6-10 word thesis>",
    "paragraphs": [
      "Paragraph 1 summarizing total mentions ({total_harvested} across {active_channel_count} of 9 channels) and sentiment split.",
      "Paragraph 2 summarizing Quora & Reddit question/debate themes citing real titles from the evidence.",
      "Paragraph 3 summarizing News/Media and owned channel balance and the core narrative gap to manage."
    ]
  }},
  "freshness_score": integer (0-100),
  "score_commentary": "2 sentence takeaway on what holds back the Brand Health Score.",
  "channel_notes": [
    {{
      "platform": "Reddit",
      "conversation_type": "Debate / Mixed | Question driven | Not applicable (consumer brand) | Polarized | Mostly positive | Brand / Trade | Brand owned | Industry / Partner",
      "note": "concise note",
      "deep_dive_read": "1-2 sentence qualitative read on this channel"
    }}
  ],
  "sentiment": {{
    "headline": "2-4 word headline e.g. A Polarized Conversation",
    "intro": "2 sentence explanation of the sentiment classification.",
    "positive_pct": integer,
    "negative_pct": integer,
    "neutral_pct": integer,
    "narrative": "2-3 sentence analytical callout explaining what drives negative vs positive share."
  }},
  "news_cards": [
    {{
      "headline": "real news/press headline from evidence",
      "url": "exact url from evidence",
      "domain": "outlet.com",
      "tone": "Positive | Negative | Neutral",
      "summary": "1-2 sentence summary of the coverage."
    }}
  ],
  "top_authority_sentiments": [
    {{
      "domain": "domain",
      "headline": "headline",
      "url": "exact url from evidence",
      "authority": integer,
      "sentiment": "Positive | Negative | Neutral"
    }}
  ],
  "top_pain_points": [
    {{
      "title": "Pain point title",
      "channels": "e.g. Quora, Reddit, Web",
      "detail": "1-2 sentence explanation."
    }}
  ],
  "thread_triage": {{
    "response_recommended_count": integer,
    "priority_threads": [
      {{
        "source": "Reddit r/... or Quora",
        "title": "real thread title from evidence",
        "url": "exact url from evidence",
        "priority": "High priority | Medium priority",
        "risk_context": "1 sentence explaining why this thread matters for buyer perception & AI citations.",
        "recommendation": "Concrete, non-defensive reply strategy.",
        "draft_reply": "A concise, credible 2-3 sentence response draft ready to post."
      }}
    ]
  }},
  "response_playbook": [
    {{
      "channel": "Reddit | Quora | News | Owned Content",
      "action": "Actionable playbook rule"
    }}
  ],
  "content_strategy": [
    {{
      "pillar": "Pillar 1: ...",
      "description": "Concrete content & AEO execution plan for {market}."
    }}
  ]
}}
"""
    synth_resp = generate_with_resilience(
        client=client,
        primary_model=model_name,
        contents=synthesis_prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2,
            max_output_tokens=8192,
        ),
    )
    ai_out = safe_json_loads(synth_resp.text)
    entity = ai_out.get("entity", {"brand_name": brand, "category": "", "is_b2b_software": False})

    pos_pct = ai_out.get("sentiment", {}).get("positive_pct", 50)
    sent_score = max(0, min(100, int(pos_pct)))
    vol_score = min(100, int((total_harvested / 300) * 100))
    reach_score = min(100, int((avg_da / 1000) * 100))
    cov_score = int((active_channel_count / 9) * 100)
    fresh_score = max(0, min(100, int(ai_out.get("freshness_score", 55))))

    brand_health_score = round(
        sent_score * 0.30
        + vol_score * 0.20
        + reach_score * 0.20
        + cov_score * 0.15
        + fresh_score * 0.15
    )

    notes_by_plat = {n["platform"]: n for n in ai_out.get("channel_notes", [])}
    merged_channels = []
    for name, _, _, _ in CHANNELS:
        cnt = actual_counts.get(name, 0)
        meta = notes_by_plat.get(name, {})
        ctype = meta.get("conversation_type", "Not applicable" if cnt == 0 else "Question driven")
        if cnt == 0 and name == "G2" and not entity.get("is_b2b_software"):
            ctype = "Not applicable (consumer brand)"
        merged_channels.append(
            {
                "platform": name,
                "mentions": cnt,
                "conversation_type": ctype,
                "note": meta.get("note", ""),
                "deep_dive_read": meta.get("deep_dive_read", meta.get("note", "")),
            }
        )

    return {
        "entity": entity,
        "brand_health_score": brand_health_score,
        "total_mentions": total_harvested,
        "active_platforms": active_channel_count,
        "avg_da": avg_da,
        "search_diag": search_diag,
        "brand_meta": brand_meta,
        "subscores": {
            "Sentiment": {"score": sent_score, "weight": "30%", "basis": f"{pos_pct}% positive across analyzed web"},
            "Volume": {"score": vol_score, "weight": "20%", "basis": f"{total_harvested} total harvested mentions"},
            "Reach": {"score": reach_score, "weight": "20%", "basis": f"Avg domain authority {avg_da}/1000"},
            "Coverage": {"score": cov_score, "weight": "15%", "basis": f"{active_channel_count} of 9 platforms"},
            "Freshness": {"score": fresh_score, "weight": "15%", "basis": "Recency of indexed mentions"},
        },
        "channels": merged_channels,
        "authority_table": ai_out.get("top_authority_sentiments")
        or [
            {
                "domain": x["domain"],
                "headline": x["title"],
                "url": x["url"],
                "authority": x["authority_1000"],
                "sentiment": x.get("sentiment", "Neutral"),
            }
            for x in combined_authority_pool[:8]
        ],
        "ai": ai_out,
        "evidence": evidence,
    }


def _pdf_safe(text: str, max_token_len: int = 55) -> str:
    """Normalizes Unicode punctuation and breaks long unbroken tokens so fpdf2 never runs out of horizontal width."""
    if text is None:
        return ""
    s = str(text)
    replacements = {
        "\u2014": "--",
        "\u2013": "-",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2026": "...",
        "\u2022": "*",
        "\u2192": "->",
        "\u2197": "",
        "\u20b9": "INR ",
    }
    for k, v in replacements.items():
        s = s.replace(k, v)
    s = s.encode("latin-1", "ignore").decode("latin-1")
    s = re.sub(r"\s+", " ", s).strip()

    if max_token_len > 0:
        parts = []
        for tok in s.split(" "):
            if len(tok) > max_token_len:
                chunks = [tok[i : i + max_token_len] for i in range(0, len(tok), max_token_len)]
                parts.append(" ".join(chunks))
            else:
                parts.append(tok)
        s = " ".join(parts)
    return s


def build_report_pdf_bytes(report: dict, crawl: dict, market: str) -> bytes:
    entity = report.get("entity", {})
    ai = report.get("ai", {})
    sent = ai.get("sentiment", {})
    channels = report.get("channels", [])
    exec_sum = ai.get("executive_summary", {})
    triage = ai.get("thread_triage", {})

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_margins(left=12, top=12, right=12)
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    def mc(h: float, txt: str, max_tok: int = 55):
        safe = _pdf_safe(txt, max_token_len=max_tok)
        if not safe:
            return
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(w=0, h=h, text=safe)

    pdf.set_fill_color(11, 15, 20)
    pdf.rect(0, 0, 210, 44, style="F")
    pdf.set_xy(14, 10)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(34, 211, 238)
    pdf.cell(0, 9, _pdf_safe(entity.get("brand_name", "Brand"), 40), new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(14)
    pdf.set_font("Helvetica", "B", 13)
    pdf.set_text_color(248, 250, 252)
    pdf.cell(0, 7, "Brand Intelligence & AEO Audit Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_x(14)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(148, 163, 184)
    meta_line = (
        f"Domain: {crawl.get('domain', '')}  |  Market: {market}  |  "
        f"Date: {datetime.date.today().strftime('%B %d, %Y')}"
    )
    pdf.cell(0, 6, _pdf_safe(meta_line, 80), new_x="LMARGIN", new_y="NEXT")

    pdf.set_xy(pdf.l_margin, 50)

    pdf.set_text_color(15, 23, 42)
    pdf.set_font("Helvetica", "B", 10)
    kpi_text = (
        f"Health: {report.get('brand_health_score', 0)}/100  |  "
        f"Mentions: {report.get('total_mentions', 0)}  |  "
        f"Active: {report.get('active_platforms', 0)}/9  |  "
        f"Negative: {sent.get('negative_pct', 0)}%"
    )
    pdf.set_fill_color(241, 245, 249)
    pdf.cell(0, 10, _pdf_safe(kpi_text, 90), border=1, align="C", fill=True, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    def section_header(num: str, title: str):
        pdf.ln(3)
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(8, 145, 178)
        pdf.cell(0, 4, _pdf_safe(f"// {num}", 60), new_x="LMARGIN", new_y="NEXT")
        pdf.set_x(pdf.l_margin)
        pdf.set_font("Helvetica", "B", 12.5)
        pdf.set_text_color(15, 23, 42)
        mc(6.5, title, max_tok=60)
        pdf.set_draw_color(203, 213, 225)
        y_line = pdf.get_y()
        pdf.line(pdf.l_margin, y_line, 210 - pdf.r_margin, y_line)
        pdf.ln(2.5)

    section_header("01 EXECUTIVE SUMMARY", exec_sum.get("headline", "Executive Summary"))
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(51, 65, 85)
    for para in exec_sum.get("paragraphs", []):
        mc(5.5, para)
        pdf.ln(1.5)

    section_header("02 BRAND HEALTH SCORE", f"Overall Score: {report.get('brand_health_score', 0)}/100")
    pdf.set_font("Helvetica", "", 9.5)
    for label, obj in report.get("subscores", {}).items():
        line = f"- {label}: {obj.get('score', 0)}/100 ({obj.get('weight', '')}) -- {obj.get('basis', '')}"
        mc(5.2, line)
    if ai.get("score_commentary"):
        pdf.ln(1)
        pdf.set_font("Helvetica", "I", 9.2)
        mc(5.0, ai["score_commentary"])

    section_header("03 CHANNEL OVERVIEW", "Where Your Brand Lives Online")
    usable_w = 210 - pdf.l_margin - pdf.r_margin
    w_plat, w_cnt, w_type = 30, 20, 46
    w_note = usable_w - (w_plat + w_cnt + w_type)

    pdf.set_font("Helvetica", "B", 9)
    pdf.set_fill_color(226, 232, 240)
    pdf.set_x(pdf.l_margin)
    pdf.cell(w_plat, 7, "Platform", border=1, fill=True)
    pdf.cell(w_cnt, 7, "Mentions", border=1, align="C", fill=True)
    pdf.cell(w_type, 7, "Type", border=1, fill=True)
    pdf.cell(w_note, 7, "Note", border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 8.8)
    for ch in channels:
        pdf.set_x(pdf.l_margin)
        pdf.cell(w_plat, 6.5, _pdf_safe(ch.get("platform", ""), 20)[:18], border=1)
        pdf.cell(w_cnt, 6.5, str(ch.get("mentions", 0)), border=1, align="C")
        pdf.cell(w_type, 6.5, _pdf_safe(ch.get("conversation_type", ""), 30)[:28], border=1)
        pdf.cell(w_note, 6.5, _pdf_safe(ch.get("note", ""), 55)[:54], border=1, fill=False, new_x="LMARGIN", new_y="NEXT")

    section_header("04 SENTIMENT ANALYSIS", sent.get("headline", "Sentiment Breakdown"))
    pdf.set_font("Helvetica", "B", 10)
    mc(
        6,
        f"Positive: {sent.get('positive_pct', 0)}%  |  "
        f"Negative: {sent.get('negative_pct', 0)}%  |  "
        f"Neutral: {sent.get('neutral_pct', 0)}%",
    )
    pdf.set_font("Helvetica", "", 9.8)
    if sent.get("narrative"):
        mc(5.5, sent["narrative"])

    section_header("05 NEWS & MEDIA COVERAGE", "Press & Earned Media")
    for idx, nc in enumerate(ai.get("news_cards", [])[:6], start=1):
        pdf.set_font("Helvetica", "B", 9.5)
        mc(5, f"{idx}. [{nc.get('tone', 'Neutral')}] {nc.get('headline', '')} ({nc.get('domain', '')})")
        pdf.set_font("Helvetica", "", 9)
        mc(4.8, nc.get("summary", ""))
        pdf.ln(1.5)

    section_header("06 COMPETITOR LANDSCAPE", "Direct Competitors & Category Pressure")
    pdf.set_font("Helvetica", "", 9.5)
    for dc in entity.get("direct_competitors", []):
        mc(5, f"- {dc.get('domain', '')} ({dc.get('type', '')}): {dc.get('summary', '')}")
    cp = entity.get("category_pressure", {})
    if cp:
        pdf.ln(1.5)
        pdf.set_font("Helvetica", "B", 9.5)
        mc(5, f"Category Pressure ({cp.get('label', '')}): {cp.get('summary', '')}")

    section_header("07 TOP PAIN POINTS", "Core Buyer Objections")
    for idx, pp in enumerate(ai.get("top_pain_points", [])[:5], start=1):
        pdf.set_font("Helvetica", "B", 9.5)
        mc(5, f"{idx}. {pp.get('title', '')} ({pp.get('channels', '')})")
        pdf.set_font("Helvetica", "", 9)
        mc(4.8, pp.get("detail", ""))
        pdf.ln(1)

    section_header("08 FULL THREAD ANALYSIS", "High-Priority Threads & Suggested Replies")
    for pt in triage.get("priority_threads", []):
        pdf.set_font("Helvetica", "B", 9.5)
        mc(5, f"[{pt.get('priority', '')}] {pt.get('source', '')}: {pt.get('title', '')}")
        if pt.get("url"):
            pdf.set_font("Helvetica", "", 8.2)
            pdf.set_text_color(2, 132, 199)
            mc(4.4, pt["url"], max_tok=48)
            pdf.set_text_color(51, 65, 85)
        pdf.set_font("Helvetica", "", 8.8)
        if pt.get("recommendation"):
            mc(4.8, f"Strategy: {pt['recommendation']}")
        if pt.get("draft_reply"):
            pdf.set_font("Helvetica", "I", 8.8)
            mc(4.8, f"Draft Reply: {pt['draft_reply']}")
        pdf.ln(2)

    section_header("10 RESPONSE PLAYBOOK", "Tactical Community & PR Actions")
    pdf.set_font("Helvetica", "", 9.5)
    for idx, rp in enumerate(ai.get("response_playbook", []), start=1):
        mc(5, f"{idx}. {rp.get('channel', '')}: {rp.get('action', '')}")

    section_header("11 CONTENT STRATEGY", "AEO Content & Entity Pillars")
    for cs in ai.get("content_strategy", []):
        pdf.set_font("Helvetica", "B", 9.5)
        mc(5, cs.get("pillar", ""))
        pdf.set_font("Helvetica", "", 9)
        mc(4.8, cs.get("description", ""))
        pdf.ln(1.5)

    return bytes(pdf.output())


def render_rich_thread_card(item: dict, platform: str):
    title_esc = html.escape(item.get("title", "Untitled Thread"))
    snip_raw = item.get("snippet", "").strip()
    snip_esc = html.escape(snip_raw) if snip_raw else "No preview snippet indexed for this URL."
    url_esc = html.escape(item.get("url", "#"), quote=True)
    tag_esc = html.escape(item.get("tag", platform))
    sent_val = item.get("sentiment", "Neutral")

    s_bg, s_fg = (
        ("rgba(16,185,129,0.16)", "#34d399")
        if sent_val == "Positive"
        else ("rgba(239,68,68,0.16)", "#f87171")
        if sent_val == "Negative"
        else ("rgba(148,163,184,0.16)", "#94a3b8")
    )
    t_bg, t_fg = (
        ("rgba(249,115,22,0.16)", "#fb923c")
        if platform == "Reddit"
        else ("rgba(34,211,238,0.14)", "#22d3ee")
    )

    st.markdown(
        f'<div class="thread-card">'
        f'<a class="thread-title-link" href="{url_esc}" target="_blank" rel="noopener noreferrer">{title_esc} ↗</a>'
        f'<div class="thread-snippet">{snip_esc}</div>'
        f'<div class="thread-footer">'
        f'<div>'
        f'<span class="badge" style="background:{t_bg};color:{t_fg};margin-right:6px;">{tag_esc}</span>'
        f'<span class="badge" style="background:{s_bg};color:{s_fg};">{sent_val}</span>'
        f'</div>'
        f'<a href="{url_esc}" target="_blank" rel="noopener noreferrer" style="font-family:monospace;font-size:0.75rem;color:#38bdf8;text-decoration:none;">Open source →</a>'
        f'</div></div>',
        unsafe_allow_html=True,
    )


# --- SIDEBAR NAVIGATION & INPUTS ---
with st.sidebar:
    st.markdown("### 🧬 NOVASTACKS-STYLE AUDIT")
    st.caption(f"Report Date: {datetime.date.today().strftime('%B %d, %Y')}")
    st.divider()

    api_key = st.secrets.get("GEMINI_API_KEY", "") if hasattr(st, "secrets") else ""
    if not api_key:
        api_key = st.text_input("Gemini API Key", type="password", help="Or set GEMINI_API_KEY in Streamlit Secrets")

    serper_key = st.secrets.get("SERPER_API_KEY", "") if hasattr(st, "secrets") else ""
    tavily_key = st.secrets.get("TAVILY_API_KEY", "") if hasattr(st, "secrets") else ""
    if not serper_key and not tavily_key:
        with st.expander("🔍 Search API Key (Boosts Volume to 300+)", expanded=False):
            serper_key = st.text_input(
                "Serper.dev API Key (Recommended)",
                type="password",
                help="Free 2,500 Google SERP queries at serper.dev",
            )
            tavily_key = st.text_input(
                "OR Tavily API Key",
                type="password",
                help="Optional alternative: free 1,000 searches/mo at tavily.com",
            )

    target_url = st.text_input("Target Website URL", placeholder="[https://www.naturaldiamondcouncil.com](https://www.naturaldiamondcouncil.com)")
    brand_override = st.text_input("Brand Name (optional)", placeholder="Auto-detected from site if blank")
    market = st.selectbox(
        "Target Market",
        ["India", "United States", "United Kingdom", "Singapore", "Australia", "Global"],
        index=0,
    )
    comp_input = st.text_input("Direct Competitors (optional)", placeholder="Leave blank to auto-detect")
    model_name = st.selectbox("Model", MODEL_CANDIDATES, index=0)
    run_btn = st.button("Generate Full Report", type="primary", use_container_width=True)

    st.divider()
    st.markdown(
        '<div style="font-family:monospace;font-size:0.79rem;line-height:1.95;color:#94a3b8;">'
        '<div style="color:#22d3ee;font-weight:700;">REPORT NAVIGATION</div>'
        '<a href="#cover" style="color:#cbd5e1;text-decoration:none;">Cover</a><br>'
        '<a href="#01-executive-summary" style="color:#cbd5e1;text-decoration:none;">01 Executive Summary</a><br>'
        '<a href="#02-brand-health-score" style="color:#cbd5e1;text-decoration:none;">02 Brand Health Score</a><br>'
        '<a href="#03-channel-overview" style="color:#cbd5e1;text-decoration:none;">03 Channel Overview</a><br>'
        '<a href="#04-sentiment-analysis" style="color:#cbd5e1;text-decoration:none;">04 Sentiment Analysis</a><br>'
        '<a href="#05-news-media-coverage" style="color:#cbd5e1;text-decoration:none;">05 News &amp; Media Coverage</a><br>'
        '<a href="#06-competitor-landscape" style="color:#cbd5e1;text-decoration:none;">06 Competitor Landscape</a><br>'
        '<a href="#07-top-pain-points" style="color:#cbd5e1;text-decoration:none;">07 Top Pain Points</a><br>'
        '<div style="color:#475569;font-size:0.7rem;margin-top:8px;">DEEP DIVE &amp; PLAYBOOK</div>'
        '<a href="#08-full-thread-analysis" style="color:#cbd5e1;text-decoration:none;">08 Full Thread Analysis</a><br>'
        '<a href="#09-social-media-deep-dive" style="color:#cbd5e1;text-decoration:none;">09 Social Media Deep Dive</a><br>'
        '<a href="#10-response-playbook" style="color:#cbd5e1;text-decoration:none;">10 Response Playbook</a><br>'
        '<a href="#11-content-strategy" style="color:#cbd5e1;text-decoration:none;">11 Content Strategy</a>'
        '</div>',
        unsafe_allow_html=True,
    )

# --- EXECUTION ---
if run_btn:
    if not api_key:
        st.error("Add your Gemini API Key in the sidebar or Streamlit Secrets.")
        st.stop()
    if not target_url.strip():
        st.warning("Enter a website URL first.")
        st.stop()

    clean_url = normalize_url(target_url)
    comps = [c.strip() for c in comp_input.split(",") if c.strip()][:3]

    with st.status("Running 11-Section Brand Intelligence & AEO Harvest...", expanded=True) as status:
        st.write("1/3 Crawling target URL metadata (with WAF fallback)...")
        crawl_data = crawl_homepage_resilient(clean_url)
        if crawl_data.get("crawl_blocked"):
            st.write(f"ℹ️ Site WAF blocked direct scrape ({crawl_data.get('crawl_note')}); using AI domain entity resolution.")

        st.write("2/3 Harvesting parallel Reddit, Quora, News, Web & Social threads + Domain Authority...")
        client = genai.Client(api_key=api_key)
        try:
            report = run_brand_intelligence_pipeline(
                client,
                model_name,
                crawl_data,
                market,
                comps,
                brand_override,
                serper_key=serper_key,
                tavily_key=tavily_key,
            )
        except Exception as e:
            st.error(f"API Quota / Model Error: {e}")
            st.stop()

        st.write("3/3 Computing weighted Brand Health Score, sentiment split & playbook...")
        status.update(label="Report Generated!", state="complete", expanded=False)

    st.session_state["bi_report"] = report
    st.session_state["bi_crawl"] = crawl_data
    st.session_state["bi_market"] = market

# --- RENDER REPORT ---
if "bi_report" not in st.session_state:
    st.info("👈 Paste any website URL in the left sidebar and click **Generate Full Report**.")
    st.stop()

report = st.session_state["bi_report"]
crawl = st.session_state["bi_crawl"]
active_market = st.session_state.get("bi_market", market)
entity = report["entity"]
ai = report["ai"]
channels = report["channels"]
evidence = report.get("evidence", {})
total_mentions = report["total_mentions"]
active_platforms = report["active_platforms"]
sent = ai.get("sentiment", {})
neg_share = sent.get("negative_pct", 0)
health_score = report["brand_health_score"]
search_diag = report.get("search_diag", {})

if search_diag.get("errors") and total_mentions == 0:
    st.warning(
        f"**Search Engine Notice ({search_diag.get('engine')}):** `{search_diag['errors'][0]}` — "
        "Add a free **Serper.dev API key** in the sidebar to populate all 9 platforms."
    )

pill_colors = {
    "Reddit": ("rgba(249,115,22,0.15)", "#fb923c"),
    "Quora": ("rgba(234,179,8,0.15)", "#facc15"),
    "G2": ("rgba(239,68,68,0.15)", "#f87171"),
    "Web": ("rgba(56,189,248,0.15)", "#38bdf8"),
    "News": ("rgba(16,185,129,0.15)", "#34d399"),
    "X": ("rgba(148,163,184,0.15)", "#94a3b8"),
    "YouTube": ("rgba(244,63,94,0.15)", "#fb7185"),
    "Facebook": ("rgba(59,130,246,0.15)", "#60a5fa"),
    "Instagram": ("rgba(168,85,247,0.15)", "#c084fc"),
}

# === COVER ===
st.markdown('<div id="cover"></div>', unsafe_allow_html=True)
st.markdown(f'<h1 class="hero-brand">{entity["brand_name"]}</h1>', unsafe_allow_html=True)
st.markdown('<h2 class="hero-sub">Brand Intelligence Report</h2>', unsafe_allow_html=True)
st.markdown(
    f'<div class="hero-meta">Quora, Reddit and {max(0, active_platforms - 2)} more channels for {crawl["domain"]}<br>'
    f'{datetime.date.today().strftime("%B %d, %Y")} &nbsp;|&nbsp; {active_market} Market</div>',
    unsafe_allow_html=True,
)
st.markdown(render_donut_svg(health_score, "Brand Health Score", 200), unsafe_allow_html=True)

k1, k2, k3 = st.columns(3)
with k1:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val">{total_mentions}</div><div class="kpi-lbl">Mentions</div></div>', unsafe_allow_html=True)
with k2:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val">{active_platforms} / 9</div><div class="kpi-lbl">Platforms</div></div>', unsafe_allow_html=True)
with k3:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val-red">{neg_share}%</div><div class="kpi-lbl">Negative Share</div></div>', unsafe_allow_html=True)

pills_html = '<div class="pill-row">'
for c in channels:
    p = c["platform"]
    bg, fg = pill_colors.get(p, ("rgba(148,163,184,0.15)", "#cbd5e1"))
    pills_html += f'<span class="plat-pill" style="background:{bg};color:{fg};">{p}</span>'
pills_html += "</div>"
st.markdown(pills_html, unsafe_allow_html=True)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 01 EXECUTIVE SUMMARY ===
st.markdown('<div id="01-executive-summary"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 01 EXECUTIVE SUMMARY</div>', unsafe_allow_html=True)
exec_sum = ai.get("executive_summary", {})
st.markdown(f"## {exec_sum.get('headline', 'Executive Summary')}")
for para in exec_sum.get("paragraphs", []):
    st.write(para)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 02 BRAND HEALTH SCORE ===
st.markdown('<div id="02-brand-health-score"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 02 BRAND HEALTH SCORE</div>', unsafe_allow_html=True)
st.markdown(f"## Your Brand Health: {health_score}/100")

col_ring, col_cards = st.columns([1, 1.6])
with col_ring:
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(render_donut_svg(health_score, "out of 100", 230), unsafe_allow_html=True)

with col_cards:
    for label, obj in report["subscores"].items():
        sc = obj["score"]
        sc_color = "#34d399" if sc >= 70 else "#facc15" if sc >= 45 else "#f87171"
        st.markdown(
            f'<div class="subscore-card">'
            f'<div><div style="color:#94a3b8;font-size:0.85rem;">{label}</div>'
            f'<div style="font-size:1.35rem;font-weight:800;color:{sc_color};">{sc} <span style="font-size:0.85rem;color:#64748b;">/ 100</span></div></div>'
            f'<div style="text-align:right;"><div style="font-family:monospace;font-size:0.8rem;color:#eab308;">{obj["weight"]} weight</div>'
            f'<div style="font-size:0.8rem;color:#64748b;">{obj["basis"]}</div></div>'
            f'</div>',
            unsafe_allow_html=True,
        )
st.caption(ai.get("score_commentary", ""))

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 03 CHANNEL OVERVIEW ===
st.markdown('<div id="03-channel-overview"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 03 CHANNEL OVERVIEW</div>', unsafe_allow_html=True)
st.markdown("## Where Your Brand Lives Online")

badge_styles = {
    "Debate / Mixed": ("rgba(234,179,8,0.16)", "#facc15"),
    "Polarized": ("rgba(249,115,22,0.16)", "#fb923c"),
    "Question driven": ("rgba(148,163,184,0.16)", "#cbd5e1"),
    "Not applicable": ("rgba(100,116,139,0.16)", "#94a3b8"),
    "Not applicable (consumer brand)": ("rgba(100,116,139,0.16)", "#94a3b8"),
    "Mostly positive": ("rgba(16,185,129,0.16)", "#34d399"),
    "Brand / Trade": ("rgba(148,163,184,0.16)", "#cbd5e1"),
    "Brand owned": ("rgba(34,211,238,0.16)", "#22d3ee"),
    "Industry / Partner": ("rgba(16,185,129,0.16)", "#34d399"),
}

rows_html = []
for ch in channels:
    plat = ch["platform"]
    _, p_color = pill_colors.get(plat, ("", "#22d3ee"))
    ctype = ch["conversation_type"]
    b_bg, b_fg = badge_styles.get(ctype, ("rgba(148,163,184,0.16)", "#cbd5e1"))
    rows_html.append(
        f'<tr style="border-bottom:1px solid #1a2230;">'
        f'<td style="padding:14px 18px;font-weight:700;color:{p_color};font-family:monospace;">{plat}</td>'
        f'<td style="padding:14px 18px;text-align:center;font-weight:700;color:#f8fafc;">{ch["mentions"]}</td>'
        f'<td style="padding:14px 18px;"><span class="badge" style="background:{b_bg};color:{b_fg};">{ctype}</span></td>'
        f'<td style="padding:14px 18px;color:#94a3b8;font-size:0.88rem;">{ch["note"]}</td>'
        f'</tr>'
    )

table_html = (
    '<table style="width:100%;border-collapse:collapse;background:#11161f;border-radius:10px;overflow:hidden;border:1px solid #1e293b;">'
    '<thead><tr style="border-bottom:1px solid #1e293b;text-align:left;font-family:monospace;font-size:0.78rem;color:#64748b;">'
    '<th style="padding:14px 18px;">PLATFORM</th><th style="padding:14px 18px;text-align:center;">MENTIONS</th>'
    '<th style="padding:14px 18px;">CONVERSATION TYPE</th><th style="padding:14px 18px;">NOTE</th></tr></thead><tbody>'
    + "".join(rows_html)
    + f'<tr style="background:#0d1219;"><td style="padding:14px 18px;font-weight:800;color:#f8fafc;font-family:monospace;">Total analyzed</td>'
    f'<td style="padding:14px 18px;text-align:center;font-weight:800;color:#22d3ee;">{total_mentions}</td><td></td><td></td></tr>'
    '</tbody></table>'
)
st.markdown(table_html, unsafe_allow_html=True)

with st.expander("🔎 Harvest Telemetry (Queries Run, Raw Hits vs. Kept After Filtering)"):
    tel = search_diag.get("telemetry", {})
    bmeta = report.get("brand_meta", {})
    st.caption(
        f"Engine: **{search_diag.get('engine')}** | Aliases: `{bmeta.get('brand_aliases')}` | "
        f"Debate Queries: `{bmeta.get('forum_debate_queries')}`"
    )
    if tel:
        tel_df = pd.DataFrame(
            [
                {
                    "Platform": k,
                    "Queries Run": v.get("queries_run", 0),
                    "Raw Hits": v["raw"],
                    "Kept": v["kept"],
                }
                for k, v in tel.items()
            ]
        )
        st.dataframe(tel_df, use_container_width=True, hide_index=True)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 04 SENTIMENT ANALYSIS ===
st.markdown('<div id="04-sentiment-analysis"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 04 SENTIMENT ANALYSIS</div>', unsafe_allow_html=True)
st.markdown(f"## {sent.get('headline', 'Conversation Polarity')}")
st.write(sent.get("intro", ""))

pos_p = sent.get("positive_pct", 50)
neg_p = sent.get("negative_pct", 25)
neu_p = sent.get("neutral_pct", 25)

sc1, sc2, sc3 = st.columns(3)
with sc1:
    st.markdown(f'<div class="sent-card-pos"><div style="font-family:monospace;font-size:0.75rem;color:#34d399;">POSITIVE</div><div style="font-size:2.2rem;font-weight:800;color:#34d399;">{pos_p}%</div></div>', unsafe_allow_html=True)
with sc2:
    st.markdown(f'<div class="sent-card-neg"><div style="font-family:monospace;font-size:0.75rem;color:#f87171;">NEGATIVE</div><div style="font-size:2.2rem;font-weight:800;color:#f87171;">{neg_p}%</div></div>', unsafe_allow_html=True)
with sc3:
    st.markdown(f'<div class="sent-card-neu"><div style="font-family:monospace;font-size:0.75rem;color:#94a3b8;">NEUTRAL</div><div style="font-size:2.2rem;font-weight:800;color:#e2e8f0;">{neu_p}%</div></div>', unsafe_allow_html=True)

st.markdown(
    f'<div style="margin:1.4rem 0 0.5rem 0;font-family:monospace;font-size:0.75rem;color:#64748b;">OVERALL SENTIMENT DISTRIBUTION</div>'
    f'<div style="display:flex;width:100%;height:26px;border-radius:6px;overflow:hidden;font-family:monospace;font-size:0.75rem;font-weight:700;">'
    f'<div style="width:{pos_p}%;background:#22c55e;color:#052e16;display:flex;align-items:center;justify-content:center;">{pos_p}%</div>'
    f'<div style="width:{neg_p}%;background:#ef4444;color:#fff;display:flex;align-items:center;justify-content:center;">{neg_p}%</div>'
    f'<div style="width:{neu_p}%;background:#64748b;color:#fff;display:flex;align-items:center;justify-content:center;">{neu_p}%</div>'
    f'</div><p style="color:#94a3b8;font-size:0.92rem;margin-top:0.9rem;">{sent.get("narrative", "")}</p>',
    unsafe_allow_html=True,
)

quora_items = evidence.get("Quora", [])
reddit_items = evidence.get("Reddit", [])
quora_cnt = len(quora_items)
reddit_cnt = len(reddit_items)

tq, tr = st.columns(2)
with tq:
    st.markdown(f"#### On Quora ({quora_cnt} questions)")
    if not quora_items:
        st.caption("No Quora threads captured in this run.")
    for item in quora_items[:8]:
        render_rich_thread_card(item, "Quora")

with tr:
    st.markdown(f"#### On Reddit ({reddit_cnt} threads)")
    if not reddit_items:
        st.caption("No Reddit threads captured in this run.")
    for item in reddit_items[:8]:
        render_rich_thread_card(item, "Reddit")

with st.expander(f"📂 Browse All {total_mentions} Harvested Threads & Mentions (Full Detailed Table)", expanded=False):
    tab_names = [
        f"Reddit ({reddit_cnt})",
        f"Quora ({quora_cnt})",
        f"News ({len(evidence.get('News', []))})",
        f"Web ({len(evidence.get('Web', []))})",
        "Social (X / YT / FB / IG)",
    ]
    tabs = st.tabs(tab_names)

    def render_evidence_table(items_list: list[dict]):
        if not items_list:
            st.caption("No mentions harvested for this channel.")
            return
        df = pd.DataFrame(
            [
                {
                    "Title": it.get("title", ""),
                    "Snippet / Context": it.get("snippet", ""),
                    "Tag": it.get("tag", ""),
                    "Sentiment": it.get("sentiment", "Neutral"),
                    "DA": it.get("authority_1000", 0),
                    "URL": it.get("url", ""),
                }
                for it in items_list
            ]
        )
        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True,
            column_config={
                "URL": st.column_config.LinkColumn("Source Link", display_text="Open ↗"),
                "DA": st.column_config.NumberColumn("DA (0-1000)", format="%d"),
            },
        )

    with tabs[0]:
        render_evidence_table(reddit_items)
    with tabs[1]:
        render_evidence_table(quora_items)
    with tabs[2]:
        render_evidence_table(evidence.get("News", []))
    with tabs[3]:
        render_evidence_table(evidence.get("Web", []))
    with tabs[4]:
        social_combined = (
            evidence.get("X", [])
            + evidence.get("YouTube", [])
            + evidence.get("Facebook", [])
            + evidence.get("Instagram", [])
        )
        render_evidence_table(social_combined)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 05 NEWS & MEDIA COVERAGE ===
st.markdown('<div id="05-news-media-coverage"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 05 NEWS & MEDIA COVERAGE</div>', unsafe_allow_html=True)
st.markdown("## Press & Earned Media Coverage")

for idx, nc in enumerate(ai.get("news_cards", [])[:6], start=1):
    tone = nc.get("tone", "Neutral")
    t_bg, t_fg = (
        ("rgba(16,185,129,0.16)", "#34d399")
        if tone == "Positive"
        else ("rgba(239,68,68,0.16)", "#f87171")
        if tone == "Negative"
        else ("rgba(148,163,184,0.16)", "#cbd5e1")
    )
    n_url = html.escape(nc.get("url", ""), quote=True)
    headline_html = (
        f'<a href="{n_url}" target="_blank" rel="noopener noreferrer" style="font-weight:700;color:#f8fafc;text-decoration:none;">{idx}. {html.escape(nc.get("headline", ""))} ↗</a>'
        if n_url
        else f'<span style="font-weight:700;color:#f8fafc;">{idx}. {html.escape(nc.get("headline", ""))}</span>'
    )
    st.markdown(
        f'<div class="thread-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;gap:10px;">'
        f'{headline_html}'
        f'<span class="badge" style="background:{t_bg};color:{t_fg};">{tone}</span></div>'
        f'<div style="font-family:monospace;font-size:0.78rem;color:#22d3ee;margin-bottom:4px;">{html.escape(nc.get("domain", ""))}</div>'
        f'<div style="color:#94a3b8;font-size:0.88rem;">{html.escape(nc.get("summary", ""))}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown("#### Top Web Mentions by Domain Authority (0–1000)")
if report.get("authority_table"):
    auth_df = pd.DataFrame(report["authority_table"])
    col_cfg = {"url": st.column_config.LinkColumn("Source Link", display_text="Open ↗")} if "url" in auth_df.columns else {}
    st.dataframe(auth_df, use_container_width=True, hide_index=True, column_config=col_cfg)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 06 COMPETITOR LANDSCAPE ===
st.markdown('<div id="06-competitor-landscape"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 06 COMPETITOR LANDSCAPE</div>', unsafe_allow_html=True)
st.markdown("## Direct Competitors & Category Pressure")

for dc in entity.get("direct_competitors", []):
    st.markdown(f"- **`{dc.get('domain')}`** *({dc.get('type')})*: {dc.get('summary')}")

cp = entity.get("category_pressure", {})
if cp:
    st.markdown(
        f'<div class="pressure-box">'
        f'<div style="font-family:monospace;font-size:0.76rem;color:#f87171;font-weight:700;">THE REAL PRESSURE — {cp.get("label", "").upper()}</div>'
        f'<div style="color:#e2e8f0;font-size:0.92rem;margin-top:6px;">{cp.get("summary", "")}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 07 TOP PAIN POINTS ===
st.markdown('<div id="07-top-pain-points"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 07 TOP PAIN POINTS</div>', unsafe_allow_html=True)
st.markdown("## Core Buyer Objections & Narrative Friction")

for idx, pp in enumerate(ai.get("top_pain_points", [])[:5], start=1):
    st.markdown(
        f'<div class="thread-card">'
        f'<div style="font-weight:700;color:#f8fafc;">{idx}. {html.escape(pp.get("title", ""))} '
        f'<span style="font-family:monospace;font-size:0.78rem;color:#eab308;">({html.escape(pp.get("channels", ""))})</span></div>'
        f'<div style="color:#94a3b8;font-size:0.88rem;margin-top:4px;">{html.escape(pp.get("detail", ""))}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 08 FULL THREAD ANALYSIS ===
st.markdown('<div id="08-full-thread-analysis"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 08 FULL THREAD ANALYSIS</div>', unsafe_allow_html=True)
st.markdown("## High-Priority Threads Requiring Response")

triage = ai.get("thread_triage", {})
tk1, tk2, tk3 = st.columns(3)
with tk1:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val">{total_mentions}</div><div class="kpi-lbl">Total Mentions</div></div>', unsafe_allow_html=True)
with tk2:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val-cyan">{quora_cnt + reddit_cnt}</div><div class="kpi-lbl">Quora + Reddit Threads</div></div>', unsafe_allow_html=True)
with tk3:
    st.markdown(f'<div class="kpi-box"><div class="kpi-val">{triage.get("response_recommended_count", len(triage.get("priority_threads", [])))}</div><div class="kpi-lbl">Response Recommended</div></div>', unsafe_allow_html=True)

for pt in triage.get("priority_threads", []):
    prio = pt.get("priority", "High priority")
    p_bg, p_fg = ("rgba(239,68,68,0.16)", "#f87171") if "High" in prio else ("rgba(234,179,8,0.16)", "#facc15")
    t_url = html.escape(pt.get("url", ""), quote=True)
    t_title = html.escape(pt.get("title", ""))
    title_block = (
        f'<a href="{t_url}" target="_blank" rel="noopener noreferrer" style="font-weight:700;color:#f8fafc;text-decoration:none;display:block;margin:6px 0;">{t_title} ↗</a>'
        if t_url
        else f'<div style="font-weight:700;color:#f8fafc;margin:6px 0;">{t_title}</div>'
    )
    risk_html = (
        f'<div style="color:#cbd5e1;font-size:0.86rem;margin-bottom:6px;"><strong>Why it matters:</strong> {html.escape(pt.get("risk_context", ""))}</div>'
        if pt.get("risk_context")
        else ""
    )
    draft_html = (
        f'<div class="draft-reply-box"><span style="font-family:monospace;font-size:0.72rem;color:#22d3ee;display:block;margin-bottom:4px;">SUGGESTED REPLY DRAFT</span>{html.escape(pt.get("draft_reply", ""))}</div>'
        if pt.get("draft_reply")
        else ""
    )
    st.markdown(
        f'<div class="thread-card">'
        f'<div style="display:flex;justify-content:space-between;align-items:center;">'
        f'<span style="font-family:monospace;font-size:0.78rem;color:#22d3ee;">{html.escape(pt.get("source", ""))}</span>'
        f'<span class="badge" style="background:{p_bg};color:{p_fg};">{html.escape(prio)}</span></div>'
        f'{title_block}'
        f'{risk_html}'
        f'<div style="color:#94a3b8;font-size:0.86rem;"><strong>Strategy:</strong> {html.escape(pt.get("recommendation", ""))}</div>'
        f'{draft_html}</div>',
        unsafe_allow_html=True,
    )

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 09 SOCIAL MEDIA DEEP DIVE ===
st.markdown('<div id="09-social-media-deep-dive"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 09 SOCIAL MEDIA DEEP DIVE</div>', unsafe_allow_html=True)
st.markdown("## Channel-by-Channel Qualitative Read")

dd_rows = [
    {
        "Channel": c["platform"],
        "Results": c["mentions"],
        "Qualitative Read": c["deep_dive_read"],
    }
    for c in channels
    if c["platform"] != "G2" or c["mentions"] > 0
]
st.dataframe(pd.DataFrame(dd_rows), use_container_width=True, hide_index=True)

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 10 RESPONSE PLAYBOOK ===
st.markdown('<div id="10-response-playbook"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 10 RESPONSE PLAYBOOK</div>', unsafe_allow_html=True)
st.markdown("## Tactical Community & PR Playbook")
for idx, rp in enumerate(ai.get("response_playbook", []), start=1):
    st.markdown(f"**{idx}. {rp.get('channel')}:** {rp.get('action')}")

st.markdown('<hr class="report-divider">', unsafe_allow_html=True)

# === 11 CONTENT STRATEGY ===
st.markdown('<div id="11-content-strategy"></div>', unsafe_allow_html=True)
st.markdown('<div class="section-kicker">// 11 CONTENT STRATEGY</div>', unsafe_allow_html=True)
st.markdown("## AEO Content & Entity Strategy Pillars")
for cs in ai.get("content_strategy", []):
    with st.container(border=True):
        st.markdown(f"**{cs.get('pillar')}**")
        st.write(cs.get("description"))

dl1, dl2 = st.columns(2)
with dl1:
    pdf_bytes = build_report_pdf_bytes(report, crawl, active_market)
    st.download_button(
        "📄 Download Executive Report (PDF)",
        data=pdf_bytes,
        file_name=f"brand_intelligence_{crawl['domain']}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
with dl2:
    st.download_button(
        "⬇️ Export Raw Report Data (JSON)",
        data=json.dumps(report, indent=2),
        file_name=f"brand_intelligence_{crawl['domain']}.json",
        mime="application/json",
        use_container_width=True,
    )
