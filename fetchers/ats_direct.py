"""
Direct public ATS API fetchers:
- Greenhouse, Lever, Ashby, SmartRecruiters, Workday
- Plus public Remote/Tech feeds (Remotive, Arbeitnow)
Zero login/cookies required.
"""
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


def fetch_greenhouse(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs?content=true")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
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


def fetch_lever(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://api.lever.co/v0/postings/{slug}?mode=json")
        if isinstance(data, list):
            for j in data:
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


def fetch_ashby(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://api.ashbyhq.com/posting-api/job-board/{slug}")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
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


def fetch_smartrecruiters(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for comp in boards:
        slug = comp.get("slug", "")
        if not slug:
            continue
        data = polite_get(f"https://api.smartrecruiters.com/v1/companies/{slug}/postings?limit=50")
        if data and isinstance(data.get("content"), list):
            for j in data["content"]:
                loc_obj = j.get("location") or {}
                city = loc_obj.get("city", "")
                country = loc_obj.get("country", "")
                loc = ", ".join(x for x in [city, country] if x)
                if loc_obj.get("remote"):
                    loc = f"{loc} (Remote)".strip()
                pid = j.get("id", "")
                jobs.append({
                    "id": f"sr_{slug}_{pid}",
                    "company": comp["name"],
                    "title": j.get("name", ""),
                    "location": loc,
                    "url": f"https://jobs.smartrecruiters.com/{slug}/{pid}",
                    "jd": f"{j.get('name', '')} { (j.get('department') or {}).get('label', '') } {loc}",
                    "source": "SmartRecruiters",
                })
        time.sleep(REQUEST_DELAY)
    return jobs


def fetch_workday(boards: List[Dict[str, str]]) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    wd_headers = {
        **HEADERS,
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    for comp in boards:
        tenant = comp.get("tenant", "")
        wd = comp.get("wd", "wd5")
        board = comp.get("board", "")
        if not tenant or not board:
            continue
        api_url = f"https://{tenant}.{wd}.myworkdayjobs.com/wday/cxs/{tenant}/{board}/jobs"
        payload = {"appliedFacets": {}, "limit": 20, "offset": 0, "searchText": "India"}
        try:
            resp = requests.post(api_url, headers=wd_headers, json=payload, timeout=12)
            if resp.status_code == 200:
                data = resp.json()
                for j in data.get("jobPostings", []):
                    ext_path = j.get("externalPath", "")
                    loc = j.get("locationsText", "") or "India"
                    title = j.get("title", "")
                    apply_url = f"https://{tenant}.{wd}.myworkdayjobs.com/en-US/{board}{ext_path}"
                    jobs.append({
                        "id": f"wd_{tenant}_{ext_path}",
                        "company": comp["name"],
                        "title": title,
                        "location": loc,
                        "url": apply_url,
                        "jd": f"{title} {loc} {j.get('postedOn', '')}",
                        "source": "Workday",
                    })
        except Exception:
            pass
        time.sleep(REQUEST_DELAY)
    return jobs


def fetch_public_feeds() -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for cat in ("software-dev", "data"):
        data = polite_get(f"https://remotive.com/api/remote-jobs?category={cat}&limit=40")
        if data and isinstance(data.get("jobs"), list):
            for j in data["jobs"]:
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
