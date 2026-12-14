"""
Direct public ATS API fetchers:
- Greenhouse, Lever, Ashby, SmartRecruiters
- Plus public Remote/Tech feeds (Remotive, Arbeitnow)
Direct Workday wday/cxs POSTs are disabled here to prevent HTTP 429 rate-limits
on shared GitHub Actions IPs; Workday jobs are fetched via site:myworkdayjobs.com RSS instead.
Zero login/cookies required.
"""
from datetime import datetime, timezone
import html
import re
import time
from typing import Any, Dict, List

import requests
from bs4 import BeautifulSoup

REQUEST_DELAY = 0.6
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
}


def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def polite_get(url: str, timeout: int = 12) -> Any:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=timeout)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def is_within_hours(ts_value: Any, max_hours_old: int) -> bool:
    """Return True if timestamp is within max_hours_old (or if timestamp is missing)."""
    if not max_hours_old or max_hours_old <= 0 or not ts_value:
        return True
    try:
        now = datetime.now(timezone.utc)
        if isinstance(ts_value, (int, float)):
            # Lever uses epoch milliseconds
            epoch_s = ts_value / 1000.0 if ts_value > 1e12 else float(ts_value)
            dt = datetime.fromtimestamp(epoch_s, tz=timezone.utc)
        else:
            s = str(ts_value).strip().replace("Z", "+00:00")
            dt = datetime.fromisoformat(s)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        age_hours = (now - dt).total_seconds() / 3600.0
        return age_hours <= max_hours_old
    except Exception:
        return True


def fetch_greenhouse(boards: List[Dict[str, str]], max_hours_old: int = 6) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
                if not is_within_hours(j.get("updated_at"), max_hours_old):
                    continue
                loc = (j.get("location") or {}).get("name", "")
                jobs.append({
                    "id": f"gh_{slug}_{j.get('id')}",
                    "company": comp["name"],
                    "title": j.get("title", ""),
                    "location": loc,
                    "url": j.get("absolute_url", ""),
                    "jd": clean_html(j.get("content", "")),
                    "source": "Greenhouse",
                })
        time.sleep(REQUEST_DELAY)
    return jobs


def fetch_lever(boards: List[Dict[str, str]], max_hours_old: int = 6) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        if isinstance(data, list):
            for j in data:
                if not is_within_hours(j.get("createdAt"), max_hours_old):
                    continue
                cats = j.get("categories") or {}
                loc = cats.get("location", "") or ", ".join(cats.get("allLocations") or [])
                jd_raw = f"{j.get('descriptionPlain', '')} {j.get('additionalPlain', '')}".strip()
                if not jd_raw:
                    jd_raw = clean_html(j.get("description", ""))
                jobs.append({
                    "id": f"lv_{slug}_{j.get('id')}",
                    "company": comp["name"],
                    "title": j.get("text", ""),
                    "location": loc,
                    "url": j.get("hostedUrl", ""),
                    "jd": jd_raw,
                    "source": "Lever",
                })
        time.sleep(REQUEST_DELAY)
    return jobs


def fetch_ashby(boards: List[Dict[str, str]], max_hours_old: int = 6) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
                if not is_within_hours(j.get("publishedAt") or j.get("publishedDate"), max_hours_old):
                    continue
                loc = j.get("location", "")
                if j.get("isRemote") and "remote" not in loc.lower():
                    loc = f"{loc} (Remote)".strip()
                jobs.append({
                    "id": f"ash_{slug}_{j.get('id')}",
                    "company": comp["name"],
                    "title": j.get("title", ""),
                    "location": loc,
                    "url": j.get("jobUrl", "") or j.get("applyUrl", ""),
                    "jd": clean_html(j.get("descriptionHtml", "") or j.get("descriptionPlain", "")),
                    "source": "Ashby",
                })
        time.sleep(REQUEST_DELAY)
    return jobs


def _parse_sr_postings(slug: str, comp_name: str, data: Dict[str, Any], max_hours_old: int) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for j in data.get("content", []):
        if not is_within_hours(j.get("releasedDate"), max_hours_old):
            continue
        loc_obj = j.get("location") or {}
        city = loc_obj.get("city", "")
        country = loc_obj.get("country", "")
        loc = ", ".join(x for x in [city, country] if x)
        if country.lower() == "in" and "india" not in loc.lower():
            loc = f"{loc}, India".strip(", ")
        if loc_obj.get("remote"):
            loc = f"{loc} (Remote)".strip()
        pid = j.get("id", "")
        out.append({
            "id": f"sr_{slug}_{pid}",
            "company": comp_name,
            "title": j.get("name", ""),
            "location": loc or "India",
            "url": f"https://jobs.smartrecruiters.com/{slug}/{pid}",
            "jd": f"{j.get('name', '')} {(j.get('department') or {}).get('label', '')} {loc}",
            "source": "SmartRecruiters",
        })
    return out


def fetch_smartrecruiters(boards: List[Dict[str, str]], max_hours_old: int = 6) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        url_in = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?country=in&limit=100"
        try:
            resp = requests.get(url_in, headers=HEADERS, timeout=12)
            if resp.status_code in (400, 404):
                print(f"[SmartRecruiters WARNING] {comp['name']} ({slug}) returned HTTP {resp.status_code}")
            elif resp.status_code == 200:
                data = resp.json()
                parsed = _parse_sr_postings(slug, comp["name"], data, max_hours_old)
                if not parsed:
                    url_q = f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?q=India&limit=100"
                    resp_q = requests.get(url_q, headers=HEADERS, timeout=12)
                    if resp_q.status_code == 200:
                        parsed = _parse_sr_postings(slug, comp["name"], resp_q.json(), max_hours_old)
                jobs.extend(parsed)
        except Exception as exc:
            print(f"[SmartRecruiters WARNING] {comp['name']} ({slug}) error: {exc}")
        time.sleep(REQUEST_DELAY)
    return jobs


def fetch_workday(boards: List[Dict[str, str]], max_hours_old: int = 6) -> List[Dict[str, str]]:
    """
    Direct Workday wday/cxs POST requests are disabled to avoid HTTP 429 rate-limits
    on GitHub Actions datacenter IPs. Workday jobs are fetched cleanly via
    site:myworkdayjobs.com RSS queries in fetchers/search_dorks.py.
    """
    return []


<<<<<<< Updated upstream
def fetch_workday(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    """Fetch Workday postings sequentially with 1 query per company and a polite 1.8s delay."""
    jobs: List[Dict[str, str]] = []
    seen_paths = set()
    for comp in boards:
        tenant = comp.get("tenant", "")
        wd = comp.get("wd", "wd5")
        board = comp.get("board", "")
        if not tenant or not board:
            continue
        base_host = f"https://{tenant}.{wd}.myworkdayjobs.com"
        api_url = f"{base_host}/wday/cxs/{tenant}/{board}/jobs"
        wd_headers = {
            **HEADERS,
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Origin": base_host,
            "Referer": f"{base_host}/{board}",
        }
        payload = {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "India"}
        try:
            resp = requests.post(api_url, headers=wd_headers, json=payload, timeout=12)
            if resp.status_code in (400, 404, 429):
                print(f"[Workday WARNING] {comp['name']} ({tenant}.{wd}/{board}) -> HTTP {resp.status_code}")
            elif resp.status_code == 200:
                data = resp.json()
                for j in data.get("jobPostings", []):
                    ext_path = j.get("externalPath", "")
                    unique_key = f"{tenant}_{ext_path}"
                    if not ext_path or unique_key in seen_paths:
                        continue
                    loc = j.get("locationsText", "") or "India"
                    seen_paths.add(unique_key)
                    title = j.get("title", "")
                    apply_url = f"{base_host}/en-US/{board}{ext_path}"
                    jobs.append({
                        "id": f"wd_{tenant}_{ext_path}",
                        "company": comp["name"],
                        "title": title,
                        "location": loc,
                        "url": apply_url,
                        "jd": f"{title} {loc} {j.get('postedOn', '')}",
                        "source": "Workday",
                    })
        except Exception as exc:
            print(f"[Workday WARNING] {comp['name']} ({tenant}.{wd}/{board}) error: {exc}")
        time.sleep(1.8)
    return jobs

def fetch_public_feeds() -> List[Dict[str, str]]:
=======
def fetch_public_feeds(max_hours_old: int = 6) -> List[Dict[str, str]]:
>>>>>>> Stashed changes
    jobs: List[Dict[str, str]] = []
    for cat in ("software-dev", "data"):
        data = polite_get(f"https://remotive.com/api/remote-jobs?category={cat}&limit=40")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
                if not is_within_hours(j.get("publication_date"), max_hours_old):
                    continue
                loc = j.get("candidate_required_location", "") or "Remote"
                jobs.append({
                    "id": f"remotive_{j.get('id')}",
                    "company": j.get("company_name", "Unknown"),
                    "title": j.get("title", ""),
                    "location": loc,
                    "url": j.get("url", ""),
                    "jd": clean_html(j.get("description", "")),
                    "source": "Remotive",
                })
        time.sleep(REQUEST_DELAY)

    an_data = polite_get("https://www.arbeitnow.com/api/job-board-api")
    if an_data and isinstance(an_data.get("data"), list):
        for j in an_data["data"][:60]:
            if not is_within_hours(j.get("created_at"), max_hours_old):
                continue
            loc = j.get("location", "")
            if j.get("remote") and "remote" not in loc.lower():
                loc = f"{loc} (Remote)".strip()
            jobs.append({
                "id": f"arbeitnow_{j.get('slug')}",
                "company": j.get("company_name", "Unknown"),
                "title": j.get("title", ""),
                "location": loc,
                "url": j.get("url", ""),
                "jd": clean_html(j.get("description", "")),
                "source": "Arbeitnow",
            })
    return jobs
