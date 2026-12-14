"""
Public RSS & Search Dork fetcher for:
1. Public LinkedIn job views (zero login/cookies)
2. Workday portals (site:myworkdayjobs.com + 6 company-batch queries covering 70+ India employers)
3. Darwinbox portals (site:darwinbox.in)
4. Dedicated VIP Radar for Top Indian IT, Consulting & Big-4 Employers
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
    # --- Workday: 2 Broad Location Queries + 6 Company-Batch Queries (70+ India employers) ---
    (
        "Workday",
        'site:myworkdayjobs.com "India" ("Software" OR "Engineer" OR "Developer" OR "Analyst" OR "Graduate" OR "Support")',
    ),
    (
        "Workday",
        'site:myworkdayjobs.com ("Bengaluru" OR "Hyderabad" OR "Pune" OR "Gurugram" OR "Noida" OR "Mumbai" OR "Chennai" OR "Kolkata") ("Associate" OR "Trainee" OR "Fresher" OR "Engineer" OR "Analyst")',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("Accenture" OR "Deloitte" OR "PwC" OR "EY" OR "KPMG" OR "Capgemini" OR "Cognizant" OR "Infosys" OR "HCLTech" OR "Tech Mahindra" OR "DXC" OR "NTT DATA" OR "Publicis Sapient" OR "Thoughtworks") "India"',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("Barclays" OR "Citi" OR "Morgan Stanley" OR "Goldman Sachs" OR "JPMorgan" OR "Bank of America" OR "Wells Fargo" OR "HSBC" OR "Deutsche Bank" OR "UBS" OR "Standard Chartered" OR "BNY" OR "Northern Trust") "India"',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("Fidelity" OR "American Express" OR "Visa" OR "Mastercard" OR "PayPal" OR "BlackRock" OR "State Street" OR "S&P Global" OR "Moody\'s" OR "Morningstar" OR "FIS" OR "Fiserv" OR "Broadridge") "India"',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("Salesforce" OR "Adobe" OR "ServiceNow" OR "VMware" OR "Broadcom" OR "Dell" OR "HP" OR "HPE" OR "Cisco" OR "Palo Alto Networks" OR "CrowdStrike" OR "NetApp" OR "Nutanix" OR "Intuit" OR "Autodesk") "India"',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("NVIDIA" OR "Intel" OR "Qualcomm" OR "AMD" OR "Texas Instruments" OR "Micron" OR "Applied Materials" OR "Synopsys" OR "Cadence" OR "NXP" OR "Marvell" OR "Western Digital") "India"',
    ),
    (
        "Workday",
        '"myworkdayjobs.com" ("Walmart" OR "Target" OR "Lowes" OR "Tesco" OR "Bosch" OR "Continental" OR "Mercedes-Benz" OR "Volvo" OR "Honeywell" OR "Siemens" OR "Schneider Electric" OR "Philips" OR "GE HealthCare" OR "Medtronic" OR "Sanofi" OR "Abbott") "India"',
    ),
    # --- Darwinbox & VIP Radar ---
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
    seen_uids = set()

    for source_label, query in RSS_QUERIES:
        # Use at least 48h freshness window for Workday search-indexed pages
        effective_hours = max(int(max_hours_old or 6), 48) if source_label == "Workday" else int(max_hours_old or 6)
        days_param = max(1, (effective_hours + 23) // 24)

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
                    if not _entry_within_hours(entry, effective_hours):
                        continue
                    title = (entry.get("title") or "").strip()
                    link = (entry.get("link") or "").strip()
                    summary = (entry.get("summary") or title).strip()
                    if not title or not link:
                        continue
                    uid = f"rss_{hashlib.md5(link.encode('utf-8')).hexdigest()[:16]}"
                    if uid in seen_uids:
                        continue
                    seen_uids.add(uid)

                    company = "India Tech Hiring"
                    if " - " in title:
                        parts = title.rsplit(" - ", 1)
                        title_clean = parts[0].strip()
                        company = parts[1].strip()[:60]
                    else:
                        title_clean = title
                    jobs.append({
                        "id": uid,
                        "company": company,
                        "title": title_clean,
                        "location": "India",
                        "url": link,
                        "jd": summary[:2000],
                        "source": source_label,
                    })
            except Exception:
                pass
            time.sleep(0.5)
    return jobs
