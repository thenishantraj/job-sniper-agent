"""
Public RSS & Search Dork fetcher for:
1. Public LinkedIn job views (zero login/cookies)
2. Workday portals (site:myworkdayjobs.com — replaces rate-limited direct POSTs)
3. Darwinbox portals (site:darwinbox.in)
4. Dedicated VIP Radar for Top Indian IT, Consulting & Big-4 Employers:
   TCS (NQT/Off-Campus), HCLTech, Accenture, Capgemini, Cognizant, PwC,
   Deloitte, EY, KPMG, Tech Mahindra, LTIMindtree, L&T, Wipro, Infosys, IBM.
"""
from calendar import timegm
from datetime import datetime, timezone
import hashlib
import time
from typing import Dict, List
from urllib.parse import quote_plus

import feedparser
import requests

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

RSS_QUERIES = [
    (
        "LinkedIn (Public)",
        'site:linkedin.com/jobs/view ("Software Engineer" OR "Python" OR "Backend" OR "AI" OR "Data Analyst" OR "Technical Support" OR "QA") "India"',
    ),
    (
        "Workday",
        'site:myworkdayjobs.com ("India" OR "Bengaluru" OR "Hyderabad" OR "Pune" OR "Kolkata") ("Graduate" OR "Associate" OR "Analyst" OR "Software" OR "Engineer" OR "Fresher")',
    ),
    (
        "Darwinbox",
        'site:darwinbox.in ("Software Engineer" OR "Developer" OR "Analyst" OR "Graduate Engineer Trainee" OR "Technical Support") "India"',
    ),
    (
        "VIP IT & Big-4",
        '("TCS" OR "NQT" OR "HCLTech" OR "Accenture" OR "Capgemini" OR "Cognizant" OR "Infosys" OR "Wipro" OR "Tech Mahindra" OR "LTIMindtree" OR "IBM") ("Fresher" OR "Graduate Trainee" OR "Associate" OR "Junior Engineer" OR "Technical Support" OR "Off-Campus") "India" (site:linkedin.com/jobs/view OR site:myworkdayjobs.com OR careers)',
    ),
    (
        "VIP Big-4 & L&T",
        '("Deloitte" OR "EY" OR "KPMG" OR "PwC" OR "L&T") ("Analyst" OR "Associate" OR "Graduate Trainee" OR "Technical Support" OR "Software" OR "Fresher") "India" (site:linkedin.com/jobs/view OR site:myworkdayjobs.com OR careers)',
    ),
    (
        "Career Portal",
        '("Graduate Engineer Trainee" OR "Associate Software Engineer" OR "B.Tech" OR "Any Graduate") ("Fresher" OR "0-1 years") "India" (site:careers.* OR site:jobs.*)',
    ),
]


def _entry_within_hours(entry: Dict, max_hours_old: int) -> bool:
    if not max_hours_old or max_hours_old <= 0:
        return True
    parsed = entry.get("published_parsed") or entry.get("updated_parsed")
    if not parsed:
        return True
    try:
        pub_dt = datetime.fromtimestamp(timegm(parsed), tz=timezone.utc)
        age_hours = (datetime.now(timezone.utc) - pub_dt).total_seconds() / 3600.0
        return age_hours <= max_hours_old
    except Exception:
        return True


def fetch_rss_dorks(max_hours_old: int = 6) -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    days_param = max(1, (int(max_hours_old or 6) + 23) // 24)

    for source_label, query in RSS_QUERIES:
        encoded = quote_plus(query)
        urls = [
            f"https://news.google.com/rss/search?q={encoded}+when:{days_param}d&hl=en-IN&gl=IN&ceid=IN:en",
            f"https://www.bing.com/search?q={encoded}&format=rss",
        ]
        for rss_url in urls:
            try:
                resp = requests.get(rss_url, headers=HEADERS, timeout=12)
                if resp.status_code != 200:
                    continue
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:18]:
                    if not _entry_within_hours(entry, max_hours_old):
                        continue
                    title = (entry.get("title") or "").strip()
                    link = (entry.get("link") or "").strip()
                    summary = (entry.get("summary") or title).strip()
                    if not title or not link:
                        continue
                    uid = hashlib.md5(link.encode("utf-8")).hexdigest()[:16]
                    company = "India Tech Hiring"
                    if " - " in title:
                        parts = title.rsplit(" - ", 1)
                        title_clean = parts[0].strip()
                        company = parts[1].strip()[:60]
                    else:
                        title_clean = title
                    jobs.append({
                        "id": f"rss_{uid}",
                        "company": company,
                        "title": title_clean,
                        "location": "India",
                        "url": link,
                        "jd": summary[:2000],
                        "source": source_label,
                    })
            except Exception:
                pass
            time.sleep(0.8)
    return jobs
