"""
Guest-mode (no-login) job board fetcher using python-jobspy for Indeed India & Google Jobs.
Zero LinkedIn/Naukri login or cookies used — 100% account-safe.
"""
import hashlib
import time
from typing import Dict, List


SEARCH_TERMS = [
    "Software Engineer Fresher",
    "Python Developer",
    "Backend Developer",
    "Associate Software Engineer",
    "AI ML Engineer",
]


def fetch_jobspy_boards() -> List[Dict[str, str]]:
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("python-jobspy not installed; skipping Indeed/Google Jobs.")
        return []

    jobs: List[Dict[str, str]] = []
    for term in SEARCH_TERMS:
        try:
            df = scrape_jobs(
                site_name=["indeed", "google"],
                search_term=term,
                location="India",
                results_wanted=12,
                hours_old=12,
                country_indeed="India",
                verbose=0,
            )
            if df is None or df.empty:
                continue
            for _, row in df.iterrows():
                title = str(row.get("title") or "").strip()
                company = str(row.get("company") or "Unknown").strip()
                url = str(row.get("job_url") or row.get("job_url_direct") or "").strip()
                loc = str(row.get("location") or "India").strip()
                desc = str(row.get("description") or title).strip()
                site = str(row.get("site") or "JobBoard").strip().title()
                if not title or not url:
                    continue
                uid = hashlib.md5(url.encode("utf-8")).hexdigest()[:16]
                jobs.append({
                    "id": f"js_{site.lower()}_{uid}",
                    "company": company,
                    "title": title,
                    "location": loc,
                    "url": url,
                    "jd": desc[:3000],
                    "source": site if site != "Google" else "Google Jobs",
                })
        except Exception as exc:
            print(f"JobSpy warning for '{term}': {exc}")
        time.sleep(1.0)
    return jobs
