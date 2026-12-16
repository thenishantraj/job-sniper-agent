<div align="center">

<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=26&duration=3200&pause=1000&color=38BDF8&center=true&vCenter=true&width=820&lines=Job+Sniper+Agent+%E2%80%94+Autonomous+Career+Radar;929%2B+Employers+%E2%80%A2+45+Telegram+Channels+%E2%80%A2+Zero+Login+Risk;Real-Time+Discovery+Every+30+Minutes+at+%240%2FMonth" alt="Typing SVG" />

<br/>

[![Live Command Center](https://img.shields.io/badge/LIVE_DASHBOARD-Netlify_UI-00C7B7?style=for-the-badge&logo=netlify&logoColor=white)](https://nishant-job-portal.netlify.app/)
[![ATS Resume API](https://img.shields.io/badge/LIVE_API-ATS_Resume_Forge-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://ats-resume-forge.onrender.com/)
[![Telegram Bot](https://img.shields.io/badge/TELEGRAM_BOT-@nishant__sniper__bot-26A5E4?style=for-the-badge&logo=telegram&logoColor=white)](https://t.me/nishant_sniper_bot)
[![Architecture](https://img.shields.io/badge/ARCHITECTURE-Serverless_Cloud-6366F1?style=for-the-badge&logo=githubactions&logoColor=white)](#ecosystem-architecture)
[![Status](https://img.shields.io/badge/STATUS-Production_Active-10B981?style=for-the-badge)](#real-world-impact)

<br/>

![Python](https://img.shields.io/badge/Python_3.11-3776AB?style=for-the-badge&logo=python&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)
![BeautifulSoup](https://img.shields.io/badge/BeautifulSoup4-43B02A?style=for-the-badge)
![Feedparser](https://img.shields.io/badge/RSS_%26_ATS_APIs-F59E0B?style=for-the-badge&logo=rss&logoColor=white)

</div>

---

## Project Vision

Early-career software, AI/ML, and analytics openings frequently saturate within hours of publication, while listings remain fragmented across hundreds of Applicant Tracking Systems (ATS), regional job boards, and off-campus social channels. **Job Sniper Agent** eliminates manual job hunting by operating as a **100% cloud-hosted, zero-login autonomous discovery engine** that continuously scans **929+ employers** and **45 public Telegram channels**, resolves third-party links to official company portals, scores fresher eligibility, and delivers instant alerts every 30 minutes at **$0/month**.

---

## Key Capabilities & Technical Highlights

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🌐 929+ Employer Multi-Portal Radar</h3>
      <ul>
        <li><b>Direct ATS JSON Ingestion:</b> Polls unauthenticated public boards across <b>Greenhouse</b>, <b>Lever</b>, <b>Ashby</b>, and <b>SmartRecruiters</b>.</li>
        <li><b>Workday Batched RSS Engine:</b> Covers 70+ enterprise MNCs &amp; global banking GCCs without triggering datacenter rate limits.</li>
        <li><b>VIP Big-4 &amp; Indian IT Radar:</b> Dedicated tracking for TCS NQT, Infosys, Wipro, HCLTech, Accenture, Capgemini, Cognizant, Deloitte, EY, KPMG, PwC, and IBM.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>🔗 45-Channel Telegram 2-Hop Resolver</h3>
      <ul>
        <li><b>Login-Free Channel Preview Scraping:</b> Concurrently inspects 45 public off-campus channels without any user session or cookie risk.</li>
        <li><b>2-Hop Official Link Extraction:</b> Automatically follows intermediate job-blog/shortener URLs to extract the genuine official ATS/career portal link and full JD text.</li>
        <li><b>Noise Gatekeeper:</b> Filters out non-technical government exam posts while preserving CS/IT technical overrides.</li>
      </ul>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>🎯 Deterministic Fresher &amp; Geo Scoring</h3>
      <ul>
        <li><b>0–100% Weighted Scoring:</b> Evaluates role relevance, verified skill overlap, fresher/graduate signals, and VIP employer boosts.</li>
        <li><b>Strict Hard Exclusions:</b> Automatically drops senior/lead/manager roles (3+ years) and non-aligned stacks.</li>
        <li><b>India &amp; Global Remote Filter:</b> Captures all Indian cities (Office/Hybrid/WFH) plus genuinely Global/APAC remote roles.</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>⚡ Serverless Execution &amp; Live Feed Sync</h3>
      <ul>
        <li><b>Concurrent Cloud Pipeline:</b> Completes full multi-portal sweeps in <b>30–50 seconds</b> on GitHub Actions.</li>
        <li><b>Rolling Deduplication:</b> Tracks up to 1,500 seen job IDs and publishes the latest 500 matched openings to a structured JSON feed.</li>
        <li><b>Instant Mobile Alerts:</b> Streams formatted HTML alerts (<code>&ge;45%</code> match) directly to <b>@nishant_sniper_bot</b>.</li>
      </ul>
    </td>
  </tr>
</table>

---

## Ecosystem Architecture

```mermaid
flowchart LR
    A["cron-job.org<br/>30-Min Autonomous Trigger"] -->|REST Dispatch| B["GitHub Actions Runner<br/>Job Sniper Agent"]
    B -->|Concurrent Fetch| C["929+ Employers<br/>ATS APIs • Workday • Indeed"]
    B -->|Concurrent Scrape + 2-Hop| D["45 Public Telegram Channels<br/>Official Apply & Full JD"]
    C --> E["Deterministic Scorer<br/>India/Remote • Fresher • >=45%"]
    D --> E
    E -->|Instant Push| F["Telegram Alert Bot<br/>@nishant_sniper_bot"]
    E -->|Structured Feed| G["Live JSON Feed<br/>Latest 500 Matched Jobs"]
    G -->|Real-Time Sync| H["Career Command Center<br/>Netlify Dashboard UI"]
    H -->|1-Click Tailored PDF| I["ATS Resume Forge<br/>Render Docker + Tectonic"]
```

---

## Real-World Impact

- **Zero Account-Ban Risk:** Operates exclusively on public unauthenticated ATS endpoints, guest-mode job feeds, and public search RSS—zero LinkedIn or Naukri cookies required.
- **High-Signal Off-Campus Capture:** Surfaces verified openings from EXL, HCLTech, IQVIA, Accenture, and Fiserv within minutes of posting, complete with direct official apply URLs.
- **Seamless End-to-End Integration:** Powers the live [Career Command Center](https://nishant-job-portal.netlify.app/) and pairs directly with [ATS Resume Forge](https://ats-resume-forge.onrender.com/) for 1-click tailored 1-page PDF resume generation.

---

## Live Ecosystem Cross-Links

| Component | Purpose | Live Endpoint / Repository |
| :--- | :--- | :--- |
| **Career Command Center (UI)** | Interactive job dashboard, filters &amp; tracker | [nishant-job-portal.netlify.app](https://nishant-job-portal.netlify.app/) |
| **ATS Resume Forge (API)** | On-demand 1-page LaTeX resume compiler | [ats-resume-forge.onrender.com](https://ats-resume-forge.onrender.com/) |
| **Telegram Alert Bot** | Real-time mobile push notifications | `@nishant_sniper_bot` |
| **Repo 1 — Job Sniper Agent** | Multi-portal discovery &amp; 2-hop resolver | [github.com/thenishantraj/job-sniper-agent](https://github.com/thenishantraj/job-sniper-agent) |
| **Repo 2 — ATS Resume Forge** | FastAPI + Gemini + Tectonic PDF engine | [github.com/thenishantraj/ats-resume-forge](https://github.com/thenishantraj/ats-resume-forge) |
| **Repo 3 — Job Portal UI** | Zero-build Netlify dashboard frontend | [github.com/thenishantraj/job-portal-ui](https://github.com/thenishantraj/job-portal-ui) |

---

<div align="center">

### Developed By Nishant Raj

[![LinkedIn](https://img.shields.io/badge/LinkedIn-Nishant_Raj-0A66C2?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/nishant-raj-82972b208/)
[![GitHub](https://img.shields.io/badge/GitHub-thenishantraj-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/thenishantraj)
[![Email](https://img.shields.io/badge/Email-nishantraj6581%40gmail.com-EA4335?style=for-the-badge&logo=gmail&logoColor=white)](mailto:nishantraj6581@gmail.com)

</div>
