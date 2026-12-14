"""
Cloud-Hosted Multi-Portal Job Sniper Agent (GitHub Actions + Telegram)
Concurrently fetches from Greenhouse, Lever, Ashby, SmartRecruiters, Workday,
Remotive, Arbeitnow, Indeed India, Google Jobs (guest mode), and Public RSS Dorks
(LinkedIn public views & Darwinbox — zero login/cookies, 100% account-safe).
"""
from concurrent.futures import ThreadPoolExecutor, as_completed
import html
import json
import os
import re
import time
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import requests

from fetchers.ats_direct import (
    fetch_ashby,
    fetch_greenhouse,
    fetch_lever,
    fetch_public_feeds,
    fetch_smartrecruiters,
    fetch_workday,
)
from fetchers.job_boards import fetch_jobspy_boards
from fetchers.search_dorks import fetch_rss_dorks

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(BASE_DIR, "profile_config.json")
COMPANIES_PATH = os.path.join(BASE_DIR, "companies.json")
SEEN_PATH = os.path.join(BASE_DIR, "seen_jobs.json")

MAX_SEEN_IDS = 1500
MIN_MATCH_SCORE = 45

SENIOR_PATTERNS = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|head|architect|"
    r"vp|vice president|chief|distinguished|fellow|"
    r"[3-9]\+?\s*years?|1[0-9]\+?\s*years?)\b",
    re.IGNORECASE,
)

FRESHER_PATTERNS = re.compile(
    r"\b(fresher|entry[\s-]?level|graduate|new grad|junior|jr\.?|associate|"
    r"trainee|get|0[\s-]?1\s*years?|0[\s-]?2\s*years?|sde[\s-]?1|sde[\s-]?i)\b",
    re.IGNORECASE,
)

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


def load_json(path: str, default: Any) -> Any:
    if not os.path.isfile(path):
        return default
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path: str, data: Any) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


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


def is_location_match(location_str: str) -> bool:
    if not location_str:
        return False
    loc_clean = location_str.strip()
    if INDIA_LOCATION_PATTERNS.search(loc_clean):
        return True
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
        core_title_words = [
            "software", "backend", "python", "developer", "engineer",
            "ai", "ml", "data", "analyst", "sde", "trainee",
        ]
        hits = sum(1 for w in core_title_words if re.search(rf"\b{w}\b", title_l))
        role_score = min(35, hits * 15)

    if role_score == 0:
        return (0, [])

    # 2. Technical skill overlap (up to 45 pts, strictly excluding C++)
    matched_skills = []
    for skill in profile.get("skills", []):
        if skill.strip().lower() == "c++":
            continue
        pattern = re.compile(rf"(?<![a-z0-9]){re.escape(skill.lower())}(?![a-z0-9])")
        if pattern.search(combined_l):
            matched_skills.append(skill)

    skill_score = min(45, len(matched_skills) * 7)

    # 3. Fresher / Entry-level signal (up to 15 pts)
    fresher_score = 15 if FRESHER_PATTERNS.search(combined_l) else 8

    total = min(100, role_score + skill_score + fresher_score)
    return (total, matched_skills[:10])


def send_telegram_alert(token: str, chat_id: str, job: Dict[str, Any]) -> bool:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    skills_str = ", ".join(job["matched_skills"]) if job["matched_skills"] else "General Engineering Fit"
    summary_escaped = html.escape(extract_jd_summary(job["jd"], max_lines=4))

    message = (
        f"🎯 <b>{html.escape(job['company'])}</b> — <b>{html.escape(job['title'])}</b>\n"
        f"📍 <b>Location:</b> {html.escape(job['location'] or 'India')} | 🌐 <b>Portal:</b> {html.escape(job['source'])}\n"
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
    start_ts = time.time()
    profile = load_json(PROFILE_PATH, {})
    companies_data = load_json(COMPANIES_PATH, {})
    seen_ids: List[str] = load_json(SEEN_PATH, [])
    seen_set = set(seen_ids)

    ats_boards = companies_data.get("ats_boards", {}) if isinstance(companies_data, dict) else {}

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("WARNING: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set. Running in dry-run log mode.")

    tasks = [
        ("Greenhouse", fetch_greenhouse, ats_boards.get("greenhouse", [])),
        ("Lever", fetch_lever, ats_boards.get("lever", [])),
        ("Ashby", fetch_ashby, ats_boards.get("ashby", [])),
        ("SmartRecruiters", fetch_smartrecruiters, ats_boards.get("smartrecruiters", [])),
        ("Workday", fetch_workday, ats_boards.get("workday", [])),
        ("PublicFeeds", fetch_public_feeds, None),
        ("JobSpy", fetch_jobspy_boards, None),
        ("RSSDorks", fetch_rss_dorks, None),
    ]

    raw_counts: Dict[str, int] = {}
    matched_counts: Dict[str, int] = {}
    all_jobs: List[Dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        future_map = {}
        for name, fn, arg in tasks:
            fut = executor.submit(fn, arg) if arg is not None else executor.submit(fn)
            future_map[fut] = name

        for fut in as_completed(future_map):
            name = future_map[fut]
            try:
                res = fut.result()
                print(f"[{name}] fetched {len(res)} listings.")
                for j in res:
                    src = j.get("source", name)
                    raw_counts[src] = raw_counts.get(src, 0) + 1
                all_jobs.extend(res)
            except Exception as exc:
                print(f"[{name}] error: {exc}")

    print(f"[{datetime.now(timezone.utc).isoformat()}] Total fetched: {len(all_jobs)} in {time.time() - start_ts:.1f}s.")

    alerts_sent = 0
    new_matches = 0

    for job in all_jobs:
        jid = job.get("id", "")
        if not jid or jid in seen_set:
            continue

        title = job.get("title", "")
        jd = job.get("jd", "")
        location = job.get("location", "")

        if SENIOR_PATTERNS.search(title) or SENIOR_PATTERNS.search(jd[:1200]):
            continue

        if not is_location_match(location):
            continue

        score, matched_skills = score_job(title, jd, profile)
        if score < MIN_MATCH_SCORE:
            continue

        new_matches += 1
        src = job.get("source", "Other")
        matched_counts[src] = matched_counts.get(src, 0) + 1
        seen_ids.append(jid)
        seen_set.add(jid)

        job_payload = {**job, "score": score, "matched_skills": matched_skills}
        print(f"MATCH ({score}% | {job['source']}): {job['company']} - {title} [{location}]")

        if token and chat_id:
            if send_telegram_alert(token, chat_id, job_payload):
                alerts_sent += 1
            time.sleep(0.35)

    if len(seen_ids) > MAX_SEEN_IDS:
        seen_ids = seen_ids[-MAX_SEEN_IDS:]
    save_json(SEEN_PATH, seen_ids)

    portal_order = [
        ("Greenhouse", ["Greenhouse"]),
        ("Lever", ["Lever"]),
        ("Ashby", ["Ashby"]),
        ("SmartRecruiters", ["SmartRecruiters"]),
        ("Workday", ["Workday"]),
        ("Indeed", ["Indeed"]),
        ("Search/RSS", ["LinkedIn (Public)", "Darwinbox", "Career Portal"]),
        ("PublicFeeds", ["Remotive", "Arbeitnow"]),
    ]
    summary_parts = []
    for label, keys in portal_order:
        r_cnt = sum(raw_counts.get(k, 0) for k in keys)
        m_cnt = sum(matched_counts.get(k, 0) for k in keys)
        summary_parts.append(f"{label}: {r_cnt}->{m_cnt}")
    print("Portal Breakdown (Raw->Matched) | " + " | ".join(summary_parts))
    print(f"Done. New matches: {new_matches}, Telegram alerts sent: {alerts_sent}, Seen tracked: {len(seen_ids)}")


if __name__ == "__main__":
    main()
