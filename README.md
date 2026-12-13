<div align="center">

# 🎯 Job Sniper Agent

**Serverless, Cloud-Hosted Automated Job Discovery & Alert Engine**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Serverless%20Cron-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Telegram Bot API](https://img.shields.io/badge/Telegram-Instant%20Alerts-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)
[![Zero Cost](https://img.shields.io/badge/Hosting-100%25%20Cloud%20Free%20Tier-10B981?style=for-the-badge)](#)

*Automated, zero-infrastructure job intelligence that monitors 49+ tech companies and public job boards on a scheduled cloud cron, scores roles against a structured candidate profile, and delivers instant Telegram notifications.*

</div>

---

## 💡 Project Idea & Problem Statement

Job boards are noisy, slow to update, and flooded with senior roles. **Job Sniper Agent** solves this by querying **official, unauthenticated ATS endpoints** (Greenhouse, Lever, Ashby) alongside public remote feeds (Remotive, Arbeitnow) directly from **GitHub Actions**—eliminating the need for a local server, paid cloud VM, or risky browser automation.

### Key Highlights
- **100% Serverless & Always-On:** Runs autonomously on GitHub Actions (`cron`) with zero local compute or database hosting required.
- **Multi-ATS Ingestion:** Fetches live openings from **49+ product companies & startups** across Greenhouse, Lever, and Ashby APIs, plus Remotive and Arbeitnow.
- **Smart Relevance & Seniority Filtering:**
  - Automatically filters out senior/management roles (`Senior`, `Staff`, `Principal`, `Lead`, `3+ years`, etc.).
  - Targets **India (Office / Hybrid / WFH)** and **Global/APAC Remote** opportunities while blocking country-restricted remote listings.
  - Computes a **0–100% Match Score** using role title alignment, technical skill overlap, and entry-level signals.
- **Stateful Deduplication without a Database:** Tracks seen job IDs in `seen_jobs.json` (capped at the latest 1,500 entries) and commits updates back to the repository via GitHub Actions.
- **Actionable Telegram Alerts:** Sends clean HTML-formatted notifications with match score, matched skills, direct apply link, and a concise 4-line JD requirement summary.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A[GitHub Actions Cron] --> B[sniper.py Engine]
    B --> C[Greenhouse / Lever / Ashby APIs]
    B --> D[Remotive & Arbeitnow Feeds]
    C & D --> E[Seniority & Location Filter]
    E --> F[0-100% Profile Match Scorer]
    F --> G{Score >= 60% & New?}
    G -- Yes --> H[Telegram Bot Alert]
    G -- Update --> I[seen_jobs.json Auto-Commit]
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Core Language** | Python 3.11 |
| **HTTP & Parsing** | `requests`, `beautifulsoup4` |
| **Orchestration** | GitHub Actions (`schedule` + `workflow_dispatch`) |
| **Notifications** | Telegram Bot API (HTML formatting) |
| **State & Config** | JSON (`profile_config.json`, `companies.json`, `seen_jobs.json`) |

---

## 📁 Repository Structure

```text
job-sniper-agent/
├── .github/workflows/
│   └── job_sniper.yml      # Scheduled GitHub Actions workflow & auto-commit
├── sniper.py               # ATS fetcher, filter, scorer, and Telegram notifier
├── companies.json          # 49+ configured Greenhouse, Lever & Ashby slugs
├── profile_config.json     # Target roles, locations & verified technical skills
├── seen_jobs.json          # Deduplication state (auto-updated by CI)
└── requirements.txt        # Minimal Python dependencies
```

---

## 🚀 Quick Configuration

1. Fork or clone this repository.
2. Customize `profile_config.json` (target roles, locations, and skills) and `companies.json`.
3. Add `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` under **Settings → Secrets and variables → Actions**.
4. Trigger **Run workflow** in the **Actions** tab or let the scheduled cron run automatically.

---

<div align="center">
Built by <a href="https://github.com/thenishantraj">Nishant Raj</a>
</div>
