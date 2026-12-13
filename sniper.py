"""
Cloud-Hosted Job Sniper Agent (GitHub Actions + Telegram)
Fetches public ATS boards (Greenhouse, Lever, Ashby) + public remote/India feeds,
filters for fresher/entry-level relevance, scores against profile_config.json,
deduplicates via seen_jobs.json, and sends instant Telegram alerts.
"""
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import requests
from bs4 import BeautifulSoup

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(BASE_DIR, "profile_config.json")
COMPANIES_PATH = os.path.join(BASE_DIR, "companies.json")
SEEN_PATH = os.path.join(BASE_DIR, "seen_jobs.json")

REQUEST_DELAY = 1.5
MAX_SEEN_IDS = 1500
MIN_MATCH_SCORE = 60

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html;q=0.9,*/*;q=0.8",
}

SENIOR_PATTERNS = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|head|architect|"
    r"vp|vice president|chief|distinguished|fellow|"
    r"[3-9]\+?\s*years?|1[0-9]\+?\s*years?)\b",
    re.IGNORECASE,
)

FRESHER_PATTERNS = re.compile(
    r"\b(fresher|entry[\s-]?level|graduate|new grad|junior|jr\.?|associate|"
    r"0[\s-]?1\s*years?|0[\s-]?2\s*years?|sde[\s-]?1|sde[\s-]?i)\b",
    re.IGNORECASE,
)


def load_json(path: str, default: Any) -> Any:
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def clean_html(raw_html: str) -> str:
    if not raw_html:
        return ""
    unescaped = html.unescape(raw_html)
    soup = BeautifulSoup(unescaped, "html.parser")
    text = soup.get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def extract_jd_summary(jd_text: str, max_lines: int = 4) -> str:
    if not jd_text:
        return "Details available on apply page."
    sentences = re.split(r"(?<=[.!?])\s+|\s*•\s*|\s*-\s+", jd_text)
    priority_kws = (
        "python", "java", "sql", "fastapi", "django", "backend", "api",
        "rag", "llm", "ai", "ml", "machine learning", "data", "aws", "docker",
        "postgres", "mongodb", "experience", "responsibilities", "requirements",
    )
    selected = []
    for s in sentences:
        s_clean = s.strip()
        if 35 <= len(s_clean) <= 220 and any(k in s_clean.lower() for k in priority_kws):
            selected.append(f"• {s_clean}")
        if len(selected) >= max_lines:
            break
    if not selected:
        for s in sentences:
            s_clean = s.strip()
            if len(s_clean) >= 35:
                selected.append(f"• {s_clean[:200]}")
            if len(selected) >= max_lines:
                break
    return "\n".join(selected) if selected else jd_text[:450]


INDIA_LOCATION_PATTERNS = re.compile(
    r"\b(india|bengaluru|bangalore|pune|noida|gurugram|gurgaon|hyderabad|"
    r"mumbai|navi mumbai|thane|chennai|kolkata|delhi|new delhi|ncr|"
    r"ahmedabad|jaipur|kochi|indore|chandigarh|trivandrum|thiruvananthapuram|"
    r"coimbatore|nagpur|bhubaneswar|lucknow|patna|surat|vadodara|mysore|"
    r"karnataka|maharashtra|telangana|tamil nadu|west bengal|uttar pradesh|"
    r"haryana|kerala|gujarat|rajasthan|odisha|madhya pradesh|bihar|in-remote)\b",
    re.IGNORECASE,
)

GLOBAL_REMOTE_PATTERNS = re.compile(
    r"\b(global|worldwide|anywhere|apac|work from anywhere)\b|^remote$|^remote\s*[-–/,]\s*remote$",
    re.IGNORECASE,
)

FOREIGN_RESTRICTION_PATTERNS = re.compile(
    r"\b(u\.?s\.?a?\.?|united states|us-remote|remote in us|canada|toronto|vancouver|"
    r"united kingdom|u\.?k\.?|london|europe|emea|latam|brazil|mexico|germany|berlin|"
    r"france|paris|poland|israel|tel aviv|korea|seoul|japan|tokyo|singapore|"
    r"australia|sydney|san francisco|new york|seattle|chicago|austin|boston|"
    r"foster city|california|texas|nyc|bay area|washington)\b",
    re.IGNORECASE,
)


def is_location_match(location_str: str, preferred_locations: List[str]) -> bool:
    if not location_str:
        return False
    loc_clean = location_str.strip()
    # 1. Always allow any job inside India (Office, Hybrid, or WFH/Remote)
    if INDIA_LOCATION_PATTERNS.search(loc_clean):
        return True
    # 2. Allow international remote ONLY if genuinely Global/APAC/Worldwide/Anywhere
    #    and NOT restricted to US/UK/Canada/Europe/etc.
    if "remote" in loc_clean.lower() or GLOBAL_REMOTE_PATTERNS.search(loc_clean):
        if FOREIGN_RESTRICTION_PATTERNS.search(loc_clean):
            return False
        if GLOBAL_REMOTE_PATTERNS.search(loc_clean) or loc_clean.lower() in {"remote", "work from home", "wfh", "anywhere"}:
            return True
    return False

def score_job(title: str, jd_text: str, profile: Dict[str, Any]) -> Tuple[int, List[str]]:
    title_l = title.lower()
    combined_l = f"{title} {jd_text}".lower()

    # 1. Role / Title relevance (up to 40 pts)
    role_score = 0
    for role in profile.get("target_roles", []):
        if role.lower() in title_l:
            role_score = 40
            break
    if role_score == 0:
        core_title_words = ["software", "backend", "python", "developer", "engineer", "ai", "ml", "data", "analyst", "sde"]
        hits = sum(1 for w in core_title_words if re.search(rf"\b{w}\b", title_l))
        role_score = min(35, hits * 15)

    if role_score == 0:
        return (0, [])

    # 2. Technical skill overlap (up to 45 pts)
    matched_skills = []
    for skill in profile.get("skills", []):
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])")
        if pattern.search(combined_l):
            matched_skills.append(skill)

    skill_score = min(45, len(matched_skills) * 7)

    # 3. Fresher / Entry-level signal (up to 15 pts)
    fresher_score = 15 if FRESHER_PATTERNS.search(combined_l) else 8

    total = min(100, role_score + skill_score + fresher_score)
    return (total, matched_skills[:10])


def polite_get(url: str) -> Any:
    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def fetch_greenhouse(company: Dict[str, str]) -> List[Dict[str, str]]:
    url = f"https://boards-api.greenhouse.io/v1/boards/{company['slug']}/jobs?content=true"
    data = polite_get(url)
    if not data or "jobs" not in data:
        return []
    jobs = []
    for j in data["jobs"]:
        loc = (j.get("location") or {}).get("name", "")
        jobs.append({
            "id": f"gh_{company['slug']}_{j.get('id')}",
            "company": company["name"],
            "title": j.get("title", ""),
            "location": loc,
            "url": j.get("absolute_url", ""),
            "jd": clean_html(j.get("content", "")),
            "source": "Greenhouse",
        })
    return jobs


def fetch_lever(company: Dict[str, str]) -> List[Dict[str, str]]:
    url = f"https://api.lever.co/v0/postings/{company['slug']}?mode=json"
    data = polite_get(url)
    if not isinstance(data, list):
        return []
    jobs = []
    for j in data:
        cats = j.get("categories") or {}
        loc = cats.get("location", "") or ", ".join(cats.get("allLocations") or [])
        jd_raw = f"{j.get('descriptionPlain', '')} {j.get('additionalPlain', '')}"
        if not jd_raw.strip():
            jd_raw = clean_html(j.get("description", ""))
        jobs.append({
            "id": f"lv_{company['slug']}_{j.get('id')}",
            "company": company["name"],
            "title": j.get("text", ""),
            "location": loc,
            "url": j.get("hostedUrl", ""),
            "jd": jd_raw.strip(),
            "source": "Lever",
        })
    return jobs


def fetch_ashby(company: Dict[str, str]) -> List[Dict[str, str]]:
    url = f"https://api.ashbyhq.com/posting-api/job-board/{company['slug']}"
    data = polite_get(url)
    if not data or "jobs" not in data:
        return []
    jobs = []
    for j in data["jobs"]:
        loc = j.get("location", "")
        if j.get("isRemote") and "remote" not in loc.lower():
            loc = f"{loc} (Remote)".strip()
        jobs.append({
            "id": f"ash_{company['slug']}_{j.get('id')}",
            "company": company["name"],
            "title": j.get("title", ""),
            "location": loc,
            "url": j.get("jobUrl", "") or j.get("applyUrl", ""),
            "jd": clean_html(j.get("descriptionHtml", "") or j.get("descriptionPlain", "")),
            "source": "Ashby",
        })
    return jobs


def fetch_public_feeds() -> List[Dict[str, str]]:
    jobs = []
    # Remotive Software Dev & Data feeds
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

    # Arbeitnow public feed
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


def send_telegram_alert(token: str, chat_id: str, job: Dict[str, Any]) -> bool:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    skills_str = ", ".join(job["matched_skills"]) if job["matched_skills"] else "General Engineering Fit"
    summary_escaped = html.escape(extract_jd_summary(job["jd"], max_lines=4))

    message = (
        f"🎯 <b>{html.escape(job['company'])}</b> — <b>{html.escape(job['title'])}</b>\n"
        f"📍 <b>Location:</b> {html.escape(job['location'] or 'Remote / India')} | <b>ATS:</b> {html.escape(job['source'])}\n"
        f"📊 <b>Match Score:</b> <b>{job['score']}%</b>\n"
        f"🛠 <b>Matched Skills:</b> {html.escape(skills_str)}\n\n"
        f"📝 <b>Key Requirements (Copy to ATS Resume Forge):</b>\n"
        f"<pre>{summary_escaped}</pre>\n\n"
        f"🔗 <a href=\"{html.escape(job['url'])}\">Apply Directly Here</a>"
    )
    try:
        resp = requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": message,
                "parse_mode": "HTML",
                "disable_web_page_preview": True,
            },
            timeout=15,
        )
        return resp.status_code == 200
    except Exception:
        return False


def main() -> None:
    profile = load_json(PROFILE_PATH, {})
    companies = load_json(COMPANIES_PATH, [])
    seen_ids: List[str] = load_json(SEEN_PATH, [])
    seen_set = set(seen_ids)

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("WARNING: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set. Running in dry-run log mode.")

    all_jobs: List[Dict[str, str]] = []
    fetchers = {
        "greenhouse": fetch_greenhouse,
        "lever": fetch_lever,
        "ashby": fetch_ashby,
    }

    for comp in companies:
        ats = comp.get("ats", "").lower()
        fn = fetchers.get(ats)
        if fn:
            all_jobs.extend(fn(comp))
            time.sleep(REQUEST_DELAY)

    all_jobs.extend(fetch_public_feeds())
    print(f"[{datetime.now(timezone.utc).isoformat()}] Fetched {len(all_jobs)} total listings.")

    preferred_locations = profile.get("preferred_locations", [])
    alerts_sent = 0
    new_matches = 0

    for job in all_jobs:
        jid = job["id"]
        if not jid or jid in seen_set:
            continue

        title = job.get("title", "")
        jd = job.get("jd", "")
        location = job.get("location", "")

        # Skip senior / experienced roles
        if SENIOR_PATTERNS.search(title) or SENIOR_PATTERNS.search(jd[:1200]):
            continue

        # Location relevance filter
        if not is_location_match(location, preferred_locations):
            continue

        score, matched_skills = score_job(title, jd, profile)
        if score < MIN_MATCH_SCORE:
            continue

        new_matches += 1
        seen_ids.append(jid)
        seen_set.add(jid)

        job_payload = {**job, "score": score, "matched_skills": matched_skills}
        print(f"MATCH ({score}%): {job['company']} - {title} [{location}]")

        if token and chat_id:
            if send_telegram_alert(token, chat_id, job_payload):
                alerts_sent += 1
            time.sleep(0.5)

    # Cap seen_jobs.json to latest 1,500 IDs
    if len(seen_ids) > MAX_SEEN_IDS:
        seen_ids = seen_ids[-MAX_SEEN_IDS:]
    save_json(SEEN_PATH, seen_ids)

    print(f"Done. New matches: {new_matches}, Telegram alerts sent: {alerts_sent}, Seen tracked: {len(seen_ids)}")


if __name__ == "__main__":
    main()
