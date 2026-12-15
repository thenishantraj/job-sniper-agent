"""
Public Telegram Job Channels Scraper (Zero Login / Zero Account Risk)
Scrapes https://t.me/s/<channel> concurrently, resolves 2-hop blog/shortener links
to official company/ATS apply URLs & full JD text, and filters out non-tech Govt/UPSC/SSC posts.
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import hashlib
import re
from typing import Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

TELEGRAM_CHANNELS = [
    "fresherearth", "jobseekeras", "freshersvoice", "kickcharm", "jobupdates240",
    "job4softwaree", "daily_jobupdates", "job4fresherss", "seekeras", "seekerasjobs",
    "seekerasjob", "freshershunt", "work4freshers", "placementdriveofficial",
    "freshersarea", "fresher_offcampus_drives", "jobs_and_internships_updates",
    "careerwithasr", "undergraduatejob", "Walkininterview_seekeras", "seekerascommerce",
    "dot_aware", "Engineering_Govt_Private_Jobs", "Jobs_UPSC_SSC_Bank_PSU_Railway",
    "sarkari_naukri_jobs_results_news", "jobskull", "jobsgovind", "merademy",
    "jobscoupe", "SDEjobsandinternships", "jobwithmayra", "apnagovjob", "mycareernet",
    "gocareers", "way2freshers", "getjobss", "jobs_SQL", "freshersjobs24",
    "thelatest_jobsandinternships2026", "internfreak", "discussiongroip",
    "internshipsupdate", "fresheroffcampus", "jobInternship2026", "PLACEMENTLELO",
]

DIRECT_ATS_DOMAINS = (
    "myworkdayjobs.com", "greenhouse.io", "lever.co", "ashbyhq.com",
    "smartrecruiters.com", "icims.com", "oraclecloud.com", "taleo.net",
    "successfactors.com", "successfactors.eu", "darwinbox.in",
    "linkedin.com", "naukri.com", "indeed.com", "unstop.com",
    "careers.", "jobs.",
)

SKIP_LINK_DOMAINS = (
    "t.me", "telegram.me", "telegram.dog", "whatsapp.com", "chat.whatsapp.com",
    "instagram.com", "facebook.com", "twitter.com", "x.com", "youtube.com",
    "youtu.be", "play.google.com", "apps.apple.com", "pinterest.com",
)

NON_TECH_GOVT_RE = re.compile(
    r"\b(upsc|ssc\s*(cgl|chsl|mts|gd|je)?|ibps|sbi\s*clerk|rrb\s*(ntpc|group)|"
    r"railway\s*(group|constable)|constable|agniveer|army\s*rally|navy\s*ssr|"
    r"anganwadi|sarkari\s*result|admit\s*card|answer\s*key|gramin\s*dak|patwari|"
    r"police\s*bharti|forest\s*guard|tet|ctet|neet|jee)\b",
    re.IGNORECASE,
)

TECH_OVERRIDE_RE = re.compile(
    r"\b(software|developer|programmer|engineer|python|java|sql|data\s*analyst|"
    r"data\s*scientist|computer\s*science|cse|b\.?tech|it\s*officer|cyber\s*security|"
    r"ai|ml|qa|tester|technical\s*support|sde|devops|cloud)\b",
    re.IGNORECASE,
)

APPLY_BUTTON_RE = re.compile(
    r"\b(apply\s*(here|now|online|link)?|official\s*(website|link|notification|portal)|"
    r"registration\s*link|click\s*here\s*to\s*apply)\b",
    re.IGNORECASE,
)


def _is_within_hours(dt_str: str, max_hours_old: int) -> bool:
    if not dt_str or not max_hours_old or max_hours_old <= 0:
        return True
    try:
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_hours = (datetime.now(timezone.utc) - dt).total_seconds() / 3600.0
        return age_hours <= max_hours_old
    except Exception:
        return True


def _is_direct_ats_or_career(url: str) -> bool:
    u = url.lower()
    return any(dom in u for dom in DIRECT_ATS_DOMAINS)


def _is_ignored_domain(url: str) -> bool:
    host = urlparse(url).netloc.lower()
    return any(skip in host for skip in SKIP_LINK_DOMAINS)


def _resolve_2hop(url: str, fallback_text: str) -> Tuple[str, str]:
    """
    If url is a third-party job blog or shortener, fetch it, extract full article JD,
    and look for the real official/ATS apply URL.
    """
    if _is_direct_ats_or_career(url):
        return (url, fallback_text)

    try:
        resp = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
        final_url = resp.url or url
        if _is_direct_ats_or_career(final_url):
            # Even if redirected to ATS, try grabbing text if HTML
            soup = BeautifulSoup(resp.text[:150000], "html.parser")
            body_txt = re.sub(r"\s+", " ", soup.get_text(" ")).strip()
            return (final_url, body_txt[:2500] if len(body_txt) > len(fallback_text) else fallback_text)

        if resp.status_code != 200 or "text/html" not in resp.headers.get("Content-Type", ""):
            return (final_url, fallback_text)

        soup = BeautifulSoup(resp.text[:200000], "html.parser")

        # Extract full article / JD text
        article = soup.find("article") or soup.find("main") or soup.find("div", class_=re.compile(r"(post|entry|content|article)", re.I))
        if article:
            full_jd = re.sub(r"\s+", " ", article.get_text(" ")).strip()
        else:
            paras = " ".join(p.get_text(" ") for p in soup.find_all("p"))
            full_jd = re.sub(r"\s+", " ", paras).strip()

        enriched_jd = full_jd[:2800] if len(full_jd) > len(fallback_text) else fallback_text

        # Look for official ATS/Apply link inside the article/page
        search_root = article or soup
        best_url: Optional[str] = None
        for a in search_root.find_all("a", href=True):
            href = urljoin(final_url, a["href"].strip())
            if not href.startswith("http") or _is_ignored_domain(href):
                continue
            if _is_direct_ats_or_career(href):
                best_url = href
                break
            link_text = a.get_text(" ", strip=True)
            if APPLY_BUTTON_RE.search(link_text) and urlparse(href).netloc != urlparse(final_url).netloc:
                best_url = href

        return (best_url or final_url, enriched_jd)
    except Exception:
        return (url, fallback_text)


def _extract_title_company(text: str) -> Tuple[str, str]:
    lines = [re.sub(r"\s+", " ", ln).strip("•-* \t") for ln in text.splitlines() if ln.strip()]
    first_line = lines[0][:120] if lines else "Tech / Fresher Opening"
    company = "Off-Campus / Telegram"

    # Try patterns like "Company is hiring Role" or "Company: Accenture"
    m_comp = re.search(r"(?:company|organization)\s*[:\-]\s*([A-Za-z0-9 &.,'-]{2,50})", text, re.I)
    m_role = re.search(r"(?:role|position|job\s*title|profile)\s*[:\-]\s*([A-Za-z0-9 /&.,()'-]{2,80})", text, re.I)

    if m_comp:
        company = m_comp.group(1).strip()
    elif " is hiring" in first_line.lower():
        company = first_line.split(" is hiring", 1)[0].strip()[:60]
    elif " hiring " in first_line.lower():
        company = first_line.split(" hiring ", 1)[0].strip()[:60]
    elif " - " in first_line:
        company = first_line.split(" - ", 1)[0].strip()[:60]

    title = m_role.group(1).strip() if m_role else first_line
    return (title[:120], company[:60] or "Off-Campus / Telegram")


def _scrape_single_channel(channel: str, max_hours_old: int) -> List[Dict[str, str]]:
    url = f"https://t.me/s/{channel}"
    out: List[Dict[str, str]] = []
    try:
        resp = requests.get(url, headers=HEADERS, timeout=10)
        if resp.status_code != 200 or "tgme_widget_message" not in resp.text:
            return []
        soup = BeautifulSoup(resp.text, "html.parser")
        messages = soup.find_all("div", class_="tgme_widget_message")

        for msg in messages[-15:]:
            time_tag = msg.find("time", datetime=True)
            posted_at = time_tag["datetime"] if time_tag else ""
            if not _is_within_hours(posted_at, max_hours_old):
                continue

            text_div = msg.find("div", class_="tgme_widget_message_text")
            if not text_div:
                continue
            raw_text = text_div.get_text("\n", strip=True)
            if len(raw_text) < 25:
                continue

            # Skip pure non-tech Govt/UPSC/SSC/Bank posts unless tech/CS/IT mentioned
            if NON_TECH_GOVT_RE.search(raw_text) and not TECH_OVERRIDE_RE.search(raw_text):
                continue

            # Find outbound apply URL
            outbound_url = ""
            for a in text_div.find_all("a", href=True):
                href = a["href"].strip()
                if href.startswith("http") and not _is_ignored_domain(href):
                    outbound_url = href
                    break
            if not outbound_url:
                continue

            resolved_url, full_jd = _resolve_2hop(outbound_url, raw_text)
            title, company = _extract_title_company(raw_text)

            uid_hash = hashlib.md5(resolved_url.lower().encode("utf-8")).hexdigest()[:16]
            out.append({
                "id": f"tg_{uid_hash}",
                "company": company,
                "title": title,
                "location": "India",
                "url": resolved_url,
                "jd": full_jd,
                "posted_at": posted_at,
                "source": f"Telegram (@{channel})",
            })
    except Exception:
        return []
    return out


def fetch_telegram_channels(max_hours_old: int = 6) -> List[Dict[str, str]]:
    """Concurrently scrape all 45 unique public Telegram channels via t.me/s/<channel>."""
    all_jobs: List[Dict[str, str]] = []
    seen_urls = set()

    with ThreadPoolExecutor(max_workers=8) as executor:
        futures = {
            executor.submit(_scrape_single_channel, ch, max_hours_old): ch
            for ch in TELEGRAM_CHANNELS
        }
        for fut in as_completed(futures):
            try:
                res = fut.result()
                for job in res:
                    u_key = job["url"].lower().strip()
                    if u_key not in seen_urls:
                        seen_urls.add(u_key)
                        all_jobs.append(job)
            except Exception:
                pass
    return all_jobs
