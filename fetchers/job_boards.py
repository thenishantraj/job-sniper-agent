"""
Guest-mode (no-login) job board fetcher using python-jobspy for Indeed India.
Zero LinkedIn/Naukri login or cookies used — 100% account-safe.
"""
import hashlib
import time
from typing import Dict, List


SEARCH_TERMS = [
    "Software Engineer Fresher",
    "Graduate Engineer Trainee",
    "Python Developer Fresher",
    "Backend Developer",
    "Associate Software Engineer",
    "AI ML Engineer",
    "Data Analyst Business Analyst Fresher",
    "QA Software Tester Fresher",
    "Technical Support Engineer Fresher",
    "TCS HCLTech Accenture Capgemini Cognizant Fresher",
    "Deloitte EY KPMG PwC Analyst Fresher",
]


def fetch_jobspy_boards(max_hours_old: int = 6) -> List[Dict[str, str]]:
    try:
        from jobspy import scrape_jobs
    except ImportError:
        print("python-jobspy not installed; skipping Indeed.")
        return []

    jobs: List[Dict[str, str]] = []
    hours_val = max(1, int(max_hours_old or 6))
    for term in SEARCH_TERMS:
        try:
            df = scrape_jobs(
                site_name=["indeed"],
                search_term=term,
                location="India",
                results_wanted=12,
                hours_old=hours_val,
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
                if not title or not url:
                    continue
                uid = hashlib.md5(url.encode("utf-8")).hexdigest()[:16]
                jobs.append({
                    "id": f"js_indeed_{uid}",
                    "company": company,
                    "title": title,
                    "location": loc,
                    "url": url,
                    "jd": desc[:3000],
                    "source": "Indeed",
                })
        except Exception as exc:
            print(f"JobSpy warning for '{term}': {exc}")
        time.sleep(0.8)
    return jobs
