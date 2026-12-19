"""
Cloud-Hosted Multi-Portal Job Sniper Agent (GitHub Actions + Telegram)
Concurrently fetches from Greenhouse, Lever, Ashby, SmartRecruiters,
Remotive, Arbeitnow, Indeed India (guest mode), and Public RSS Dorks
(LinkedIn public views, Workday RSS, Darwinbox, and VIP IT/Big-4 Radar).
Zero login/cookies — 100% account-safe.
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
from fetchers.telegram_channels import fetch_telegram_channels

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_PATH = os.path.join(BASE_DIR, "profile_config.json")
COMPANIES_PATH = os.path.join(BASE_DIR, "companies.json")
SEEN_PATH = os.path.join(BASE_DIR, "seen_jobs.json")
JOBS_FEED_PATH = os.path.join(BASE_DIR, "jobs_feed.json")
JOBS_HISTORY_PATH = os.path.join(BASE_DIR, "jobs_history.json")

MAX_SEEN_IDS = 5000
MAX_FEED_JOBS = 2500
FEED_RETENTION_DAYS = 10
MIN_MATCH_SCORE = 40

SENIOR_PATTERNS = re.compile(
    r"\b(senior|sr\.?|staff|principal|lead|manager|director|head|architect|"
    r"vp|vice president|chief|distinguished|fellow|"
    r"[3-9]\+?\s*years?|1[0-9]\+?\s*years?)\b",
    re.IGNORECASE,
)

FRESHER_PATTERNS = re.compile(
    r"\b(fresher|freshers|entry[\s-]?level|graduate|new grad|junior|jr\.?|associate|"
    r"trainee|get|nqt|off[\s-]?campus|0[\s-]?1\s*years?|0[\s-]?2\s*years?|sde[\s-]?1|sde[\s-]?i)\b",
    re.IGNORECASE,
)

QUALIFICATION_PATTERNS = re.compile(
    r"\b(b\.?tech|b\.?e\.?|computer science|cse|information technology|artificial intelligence|"
    r"data science|cybersecurity|diploma|any bachelor|any graduate|12th pass)\b",
    re.IGNORECASE,
)

CPP_ONLY_PATTERN = re.compile(r"(?<![a-z0-9])c\+\+(?![a-z0-9])", re.IGNORECASE)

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


def _is_older_than_days(item: Dict[str, Any], days: int) -> bool:
    raw_ts = (item.get("posted_at") or item.get("discovered_at") or "").strip()
    if not raw_ts or days <= 0:
        return False
    try:
        dt = datetime.fromisoformat(raw_ts.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        age_seconds = (datetime.now(timezone.utc) - dt).total_seconds()
        return age_seconds > (days * 86400)
    except Exception:
        return False


def _to_history_entry(item: Dict[str, Any]) -> Dict[str, Any]:
    """Strip heavy description while keeping apply_url and core metadata for lifetime history."""
    return {
        "id": item.get("id", ""),
        "title": item.get("title", ""),
        "company": item.get("company", ""),
        "location": item.get("location", "India"),
        "source": item.get("source", ""),
        "match_score": item.get("match_score", 0),
        "posted_at": item.get("posted_at", ""),
        "discovered_at": item.get("discovered_at", ""),
        "apply_url": item.get("apply_url", ""),
    }


def extract_jd_summary(jd_text: str, max_lines: int = 4) -> str:
    if not jd_text:
        return "Details available on apply page."
    sentences = re.split(r"(?<=[.!?])\s+|\s*•\s*|\s*-\s+", jd_text)
    priority_kws = (
        "python", "java", "sql", "fastapi", "django", "backend", "api",
        "rag", "llm", "ai", "ml", "machine learning", "data", "aws", "docker",
        "postgres", "mongodb", "b.tech", "graduate", "fresher", "support",
        "analyst", "qa", "testing", "experience", "responsibilities", "requirements",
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


def is_cpp_only_role(title: str, jd_text: str) -> bool:
    """Reject roles that require C++ in title or rely on C++ without Python/Java/SQL."""
    if CPP_ONLY_PATTERN.search(title):
        return True
    if CPP_ONLY_PATTERN.search(jd_text):
        has_core = any(
            re.search(rf"\b{lang}\b", jd_text, re.IGNORECASE)
            for lang in ("python", "java", "sql", "javascript")
        )
        if not has_core:
            return True
    return False


def score_job(
    title: str,
    company: str,
    jd_text: str,
    profile: Dict[str, Any],
) -> Tuple[int, List[str]]:
    title_l = title.lower()
    combined_l = f"{title} {jd_text}".lower()
    company_l = company.lower()

    # 1. Role / Title relevance (up to 40 pts)
    role_score = 0
    for role in profile.get("target_roles", []):
        if role.lower() in title_l:
            role_score = 40
            break
    if role_score == 0:
        core_title_words = [
            "software", "developer", "engineer", "sde", "trainee", "get",
            "tester", "qa", "automation", "data", "scientist", "analyst",
            "sql", "database", "ai", "ml", "generative", "support",
            "service desk", "associate", "system",
        ]
        hits = sum(1 for w in core_title_words if re.search(rf"\b{re.escape(w)}\b", title_l))
        role_score = min(35, hits * 15)

    has_qual = bool(QUALIFICATION_PATTERNS.search(combined_l))
    has_fresher = bool(FRESHER_PATTERNS.search(combined_l))
    is_vip = any(v.lower() in company_l or v.lower() in combined_l for v in profile.get("vip_companies", []))

    if role_score == 0 and not (has_qual and has_fresher):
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

    # 3. Fresher, Qualification & VIP Company Boost (up to 30 pts)
    fresher_score = 15 if has_fresher else 8
    qual_boost = 15 if (has_qual and has_fresher) else (8 if has_qual else 0)
    vip_boost = 10 if is_vip else 0

    if has_qual and "Qualification Match" not in matched_skills and len(matched_skills) < 3:
        matched_skills.append("B.Tech/Graduate Eligible")

    total = min(100, role_score + skill_score + fresher_score + qual_boost + vip_boost)
    return (total, matched_skills[:10])


def send_telegram_alert(token: str, chat_id: str, job: Dict[str, Any]) -> bool:
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    skills_str = ", ".join(job["matched_skills"]) if job["matched_skills"] else "Entry-Level / Qualification Match"
    summary_escaped = html.escape(extract_jd_summary(job["jd"], max_lines=4))

    message = (
        f"🎯 <b>{html.escape(job['company'])}</b> — <b>{html.escape(job['title'])}</b>\n"
        f"📍 <b>Location:</b> {html.escape(job['location'] or 'India')} | 🌐 <b>Portal:</b> {html.escape(job['source'])}\n"
        f"📊 <b>Match Score:</b> <b>{job['score']}%</b>\n"
        f"🛠 <b>Matched Skills / Fit:</b> {html.escape(skills_str)}\n\n"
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

    max_hours_old = int(profile.get("max_hours_old", 6) or 6)
    forge_api_url = (os.getenv("FORGE_API_URL") or profile.get("forge_api_url") or "").strip()
    forge_api_secret = os.getenv("FORGE_API_SECRET", "").strip()
    ats_boards = companies_data.get("ats_boards", {}) if isinstance(companies_data, dict) else {}
    existing_feed: List[Dict[str, Any]] = load_json(JOBS_FEED_PATH, [])
    new_feed_items: List[Dict[str, Any]] = []

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        print("WARNING: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not set. Running in dry-run log mode.")

    print(f"Starting Job Sniper (max_hours_old={max_hours_old}h, min_score={MIN_MATCH_SCORE}%)...")

    tasks = [
        ("Greenhouse", fetch_greenhouse, (ats_boards.get("greenhouse", []), max_hours_old)),
        ("Lever", fetch_lever, (ats_boards.get("lever", []), max_hours_old)),
        ("Ashby", fetch_ashby, (ats_boards.get("ashby", []), max_hours_old)),
        ("SmartRecruiters", fetch_smartrecruiters, (ats_boards.get("smartrecruiters", []), max_hours_old)),
        ("Workday", fetch_workday, (ats_boards.get("workday", []), max_hours_old)),
        ("PublicFeeds", fetch_public_feeds, (max_hours_old,)),
        ("JobSpy", fetch_jobspy_boards, (max_hours_old,)),
        ("RSSDorks", fetch_rss_dorks, (max_hours_old,)),
        ("TelegramChannels", fetch_telegram_channels, (max_hours_old,)),
    ]

    raw_counts: Dict[str, int] = {}
    matched_counts: Dict[str, int] = {}
    all_jobs: List[Dict[str, str]] = []
    with ThreadPoolExecutor(max_workers=6) as executor:
        future_map = {executor.submit(fn, *args): name for name, fn, args in tasks}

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
        company = job.get("company", "")
        jd = job.get("jd", "")
        location = job.get("location", "")

        if SENIOR_PATTERNS.search(title) or SENIOR_PATTERNS.search(jd[:1200]):
            continue

        if is_cpp_only_role(title, jd):
            continue

        if not is_location_match(location):
            continue

        score, matched_skills = score_job(title, company, jd, profile)
        if score < MIN_MATCH_SCORE:
            continue

        new_matches += 1
        src = job.get("source", "Other")
        matched_counts[src] = matched_counts.get(src, 0) + 1
        seen_ids.append(jid)
        seen_set.add(jid)

        job_payload = {**job, "score": score, "matched_skills": matched_skills}
        print(f"MATCH ({score}% | {src}): {company} - {title} [{location}]")

        discovered_iso = datetime.now(timezone.utc).isoformat()
        new_feed_items.append({
            "id": jid,
            "title": title,
            "company": company,
            "location": location or "India",
            "source": src,
            "match_score": score,
            "posted_at": job.get("posted_at", ""),
            "discovered_at": discovered_iso,
            "apply_url": job.get("url", ""),
            "description": jd,
        })

        if token and chat_id:
            if send_telegram_alert(token, chat_id, job_payload):
                alerts_sent += 1
            time.sleep(0.35)

    if len(seen_ids) > MAX_SEEN_IDS:
        seen_ids = seen_ids[-MAX_SEEN_IDS:]
    save_json(SEEN_PATH, seen_ids)

    # Save structured 10-day active feed + compact lifetime history archive
    existing_history: List[Dict[str, Any]] = load_json(JOBS_HISTORY_PATH, [])
    combined_feed = list(reversed(new_feed_items)) + existing_feed

    seen_feed_ids = set()
    active_feed: List[Dict[str, Any]] = []
    overflow_items: List[Dict[str, Any]] = []
    for item in combined_feed:
        fid = item.get("id")
        if not fid or fid in seen_feed_ids:
            continue
        seen_feed_ids.add(fid)
        if _is_older_than_days(item, FEED_RETENTION_DAYS) or len(active_feed) >= MAX_FEED_JOBS:
            overflow_items.append(item)
        else:
            active_feed.append(item)

    if new_feed_items or overflow_items or not os.path.isfile(JOBS_FEED_PATH):
        save_json(JOBS_FEED_PATH, active_feed)

    if overflow_items or not os.path.isfile(JOBS_HISTORY_PATH):
        combined_history = [_to_history_entry(x) for x in overflow_items] + existing_history
        seen_hist_ids = set()
        deduped_history: List[Dict[str, Any]] = []
        for hitem in combined_history:
            hid = hitem.get("id")
            if hid and hid not in seen_hist_ids:
                seen_hist_ids.add(hid)
                deduped_history.append(_to_history_entry(hitem))
        save_json(JOBS_HISTORY_PATH, deduped_history)

    portal_order = [
        ("Greenhouse", ["Greenhouse"]),
        ("Lever", ["Lever"]),
        ("Ashby", ["Ashby"]),
        ("SmartRecruiters", ["SmartRecruiters"]),
        ("Workday", ["Workday"]),
        ("Indeed", ["Indeed"]),
        ("Search/RSS", ["LinkedIn (Public)", "Darwinbox", "Career Portal", "VIP IT & Big-4", "VIP Big-4 & L&T"]),
        ("PublicFeeds", ["Remotive", "Arbeitnow"]),
    ]
    summary_parts = []
    for label, keys in portal_order:
        r_cnt = sum(raw_counts.get(k, 0) for k in keys)
        m_cnt = sum(matched_counts.get(k, 0) for k in keys)
        summary_parts.append(f"{label}: {r_cnt}->{m_cnt}")
    tg_raw = sum(v for k, v in raw_counts.items() if k.startswith("Telegram ("))
    tg_matched = sum(v for k, v in matched_counts.items() if k.startswith("Telegram ("))
    summary_parts.append(f"Telegram: {tg_raw}->{tg_matched}")
    print("Portal Breakdown (Raw->Matched) | " + " | ".join(summary_parts))
    print(f"Done. New matches: {new_matches}, Telegram alerts sent: {alerts_sent}, Seen tracked: {len(seen_ids)}")


if __name__ == "__main__":
    main()
