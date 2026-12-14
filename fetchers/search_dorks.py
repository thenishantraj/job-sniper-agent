"""
Public RSS & Search Dork fetcher for fresh public LinkedIn job links, Darwinbox portals,
and company career pages without any login, cookies, or account risk.
"""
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
    ("LinkedIn (Public)", 'site:linkedin.com/jobs/view ("Software Engineer" OR "Python Developer" OR "Backend Developer" OR "AI Engineer") "India"'),
    ("Darwinbox", 'site:darwinbox.in ("Software Engineer" OR "Developer" OR "Analyst" OR "Graduate Engineer Trainee") "India"'),
    ("Career Portal", '("Graduate Engineer Trainee" OR "Associate Software Engineer" OR "Python Developer") "India" (site:careers.* OR site:jobs.*)'),
]


def fetch_rss_dorks() -> List[Dict[str, str]]:
    jobs: List[Dict[str, str]] = []
    for source_label, query in RSS_QUERIES:
        encoded = quote_plus(query)
        urls = [
            f"https://news.google.com/rss/search?q={encoded}+when:1d&hl=en-IN&gl=IN&ceid=IN:en",
            f"https://www.bing.com/search?q={encoded}&format=rss",
        ]
        for rss_url in urls:
            try:
                resp = requests.get(rss_url, headers=HEADERS, timeout=12)
                if resp.status_code != 200:
                    continue
                feed = feedparser.parse(resp.text)
                for entry in feed.entries[:15]:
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
            time.sleep(1.0)
    return jobs
