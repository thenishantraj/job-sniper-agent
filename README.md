<div align="center">

# 🎯 Job Sniper Agent

**Serverless Multi-Portal Job Discovery & Real-Time Alert Engine (929+ Employers)**

[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-Serverless%20Cron-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](https://github.com/features/actions)
[![Telegram Bot API](https://img.shields.io/badge/Telegram-Instant%20Alerts-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://core.telegram.org/bots/api)
[![Multi-Portal](https://img.shields.io/badge/Portals-Workday%20%7C%20ATS%20%7C%20JobSpy%20%7C%20RSS-8B5CF6?style=for-the-badge)](#)
[![Zero Cost](https://img.shields.io/badge/Hosting-100%25%20Cloud%20Free%20Tier-10B981?style=for-the-badge)](#)

*An automated, zero-infrastructure job intelligence pipeline that concurrently scans 929+ Indian tech/BFSI employers, major ATS platforms, and public job boards on GitHub Actions, scores openings against a candidate skill profile, and delivers instant Telegram notifications.*

</div>

---

## 💡 Project Overview

Finding entry-level (`0–1 years`) engineering roles in real time is difficult because job boards are noisy and flooded with senior postings. **Job Sniper Agent** solves this by running a concurrent, serverless Python pipeline on **GitHub Actions**—with zero local compute, zero paid servers, and zero risky account logins.

### ✨ Key Capabilities
- **929+ Curated Employers:** Unified directory of Indian product startups, MNCs, and BFSI tech teams (`companies.json`) mapped to public ATS endpoints.
- **Multi-Portal Concurrent Fetching (`ThreadPoolExecutor`):**
  - **Direct Public ATS APIs:** Workday (`myworkdayjobs.com`), SmartRecruiters, Greenhouse, Lever, and Ashby.
  - **Guest-Mode Job Boards:** Indeed India and Google Jobs via `python-jobspy` (no login required).
  - **Public Search & RSS Feeds:** Fresh public LinkedIn job views, Darwinbox portals, Remotive, and Arbeitnow (zero cookies/login — 100% account-safe).
- **Smart Fresher & Location Filtering:**
  - Automatically excludes senior/management roles (`Senior`, `Sr.`, `Staff`, `Principal`, `Lead`, `Manager`, `3+ years`, etc.).
  - Targets **India (Office / Hybrid / WFH)** and **Global/APAC Remote** roles while filtering out country-restricted foreign listings.
- **0–100% Skill Match Scorer:** Evaluates role title alignment, technical skill overlap, and entry-level signals, triggering instant alerts at `>= 45%` match.
- **Serverless Deduplication:** Maintains `seen_jobs.json` (capped at the latest 1,500 IDs) and auto-commits updates back to the repository via GitHub Actions.
- **Rich Telegram Alerts:** Sends HTML-formatted messages with Company, Role, Location, Source Portal, Match Score, Matched Skills, JD Summary, and Direct Apply Link.

---

## 🏗️ System Architecture

```mermaid
flowchart LR
    A[GitHub Actions Cron] --> B[sniper.py - ThreadPoolExecutor]
    B --> C[Workday & SmartRecruiters]
    B --> D[Greenhouse / Lever / Ashby]
    B --> E[Indeed & Google Jobs - JobSpy]
    B --> F[Public RSS - LinkedIn / Darwinbox / Remotive]
    C & D & E & F --> G[Seniority & India/Global Remote Filter]
    G --> H[0-100% Skill Match Scorer]
    H --> I{Score >= 45% & Unseen?}
    I -- Yes --> J[Telegram Bot Alert]
    I -- Update --> K[seen_jobs.json Auto-Commit]
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.11 (`concurrent.futures`, `re`, `json`) |
| **Scraping & Feeds** | `requests`, `beautifulsoup4`, `python-jobspy`, `feedparser` |
| **Automation & CI** | GitHub Actions (`schedule` + `workflow_dispatch`) |
| **Notifications** | Telegram Bot API (HTML formatting) |
| **Data & State** | JSON (`companies.json`, `profile_config.json`, `seen_jobs.json`) |

---


<div align="center">

### 👨‍💻 Built by **Nishant Raj**

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Nishant%20Raj-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/nishant-raj-82972b208/)
[![GitHub](https://img.shields.io/badge/GitHub-thenishantraj-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/thenishantraj)


</div>
