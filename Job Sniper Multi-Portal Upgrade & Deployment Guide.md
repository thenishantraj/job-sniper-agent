# Job Sniper Agent — Multi-Portal Upgrade & 100% Cloud Setup Guide

Yeh guide aapko batayegi ki kaise aap apni sabhi company files ko merge karke **888+ Indian companies** ke Workday, Greenhouse, Lever, Ashby, SmartRecruiters, Darwinbox, Indeed, Google Jobs, aur LinkedIn public portals se **24/7 free cloud (GitHub Actions + Telegram)** par fresh jobs nikal sakte hain—bina apne laptop ka storage ya RAM kharch kiye.

---

## Step 1: Folder Mein Files Kaise Rakhein (Antigravity Ko Dene Se Pehle)

Apne `Job_Sniper_Agent/` folder ke andar apni **4 data files** copy-paste kar dein:
1. `master_companies.json` (888 companies ki JSON list)
2. `India_Master_Tech_Employers_Directory.xlsx` (888 companies ki Master Excel sheet)
3. `India_BFSI_Banking_Tech_Expansion.xlsx` (Aapki pehli Excel file)
4. `India_BTech_CSE_Employer_Directory.xlsx` (Aapki doosri Excel file)

---

## Step 2: Antigravity Ko Dene Wala Final Upgrade Prompt

Apne `Job_Sniper_Agent/` folder ko Antigravity mein kholein aur niche diya gaya poora prompt copy-paste karke de dein:

```text
Do NOT touch or modify anything inside `ATS_Resume_Forge/` or `Organized_Career_Vault/`.
CRITICAL RULE: Do NOT create any `.venv`, do NOT run `pip install`, and do NOT execute or start any local process on my laptop so zero local disk space or RAM is used. Only generate and update lightweight code/config files inside `Job_Sniper_Agent/`.

I have placed 4 company data files inside `Job_Sniper_Agent/`:
1. `master_companies.json`
2. `India_Master_Tech_Employers_Directory.xlsx`
3. `India_BFSI_Banking_Tech_Expansion.xlsx`
4. `India_BTech_CSE_Employer_Directory.xlsx`

### Upgrade Tasks to Complete Inside `Job_Sniper_Agent/`:

1. **Merge & Upgrade `companies.json` (All 888+ Employers):**
   - Read and deduplicate all companies from `master_companies.json` and the 3 `.xlsx` files (using `openpyxl` or standard parsing—do not leave heavy temp scripts behind).
   - Upgrade `companies.json` so it stores every unique company's `Company`, `India_Locations`, `Sector_Industry`, `Target_Roles`, `Career_URL`, plus an `ats_boards` section containing verified slugs for **Greenhouse, Lever, Ashby, SmartRecruiters, and Workday** across 100+ top Indian startups, product companies, and MNCs/banks.
   - Delete the redundant `.xlsx` input files once `companies.json` is cleanly built so the repo stays lightweight.

2. **Add Multi-Portal Job Fetchers (`fetchers/` folder):**
   - **`fetchers/ats_direct.py`:** Fetch fresh jobs from Greenhouse (`boards-api.greenhouse.io`), Lever (`api.lever.co`), Ashby (`api.ashbyhq.com`), SmartRecruiters (`api.smartrecruiters.com`), and **Workday** (`https://{tenant}.wd{N}.myworkdayjobs.com/wday/cxs/{tenant}/{board}/jobs`) for MNCs/banks in `companies.json` (Accenture, Barclays, Citi, Deutsche Bank, Mastercard, NVIDIA, Salesforce, Adobe, Dell, Visa, Wells Fargo, Target, Lowe's, etc.) filtering strictly for `India` locations.
   - **`fetchers/job_boards.py`:** Use `python-jobspy` in guest mode (`site_name=["indeed", "google"]`, `country_indeed="India"`, `hours_old=4`) for `"Software Engineer Fresher"`, `"Python Developer"`, `"Backend Developer"`, `"Associate Software Engineer"`, and `"AI ML Engineer"`.
   - **`fetchers/search_dorks.py`:** Query public search/RSS feeds (Google News/Search RSS & DuckDuckGo Lite with polite delays) targeting `site:linkedin.com/jobs/view`, `site:darwinbox.in`, and custom career portals from `companies.json` posted in the last 24 hours in India/Remote (strictly zero LinkedIn login/cookies so my account stays 100% safe).

3. **Upgrade `sniper.py`, `requirements.txt`, and `.github/workflows/job_sniper.yml`:**
   - Run all fetchers concurrently via `ThreadPoolExecutor(max_workers=6)` so the entire cloud scan finishes in **under 3 minutes**.
   - Filter out senior roles (`Senior`, `Sr.`, `Staff`, `Lead`, `Manager`, `Director`, `3+ years`, `5+ years`) and score against `profile_config.json` (prioritizing Python, Java, SQL, FastAPI, Django, AI/ML, Cloud; strictly excluding C++).
   - Send instant Telegram alerts for every new job with `match_score >= 45%`, showing: Company, Role, Location, Source Portal (Workday / LinkedIn / Indeed / Greenhouse / etc.), Match Score, Matched Skills, and Direct Apply Link.
   - Update `requirements.txt` (`requests`, `beautifulsoup4`, `python-jobspy`, `feedparser`) and update `.github/workflows/job_sniper.yml` so GitHub Actions installs dependencies on the cloud runner, runs `sniper.py`, and commits `seen_jobs.json` cleanly.
   - Also generate `SETUP_AND_RUN.md` inside `Job_Sniper_Agent/` with clear instructions on how to push to GitHub and trigger every 30 minutes via `cron-job.org`.
```

---

## Step 3: GitHub Par Upload Aur Setup Kaise Karein (Zero Local Storage)

1. **GitHub Repository Banayein:**
   - GitHub.com par jayein aur ek naya repository banayein (e.g., `job-sniper-agent`).
   - **Tip:** Free tier par unlimited Actions minutes ke liye ise **Public** rakhein (aapke tokens encrypted Secrets mein rahenge, kisi ko nahi dikhenge). Agar **Private** rakhte hain toh mahine mein 2,000 minutes free milte hain.
2. **Code Upload Karein:**
   - `Job_Sniper_Agent/` ke andar ki saari files (`.github/` folder ke saath) GitHub repo mein push ya upload kar dein.
   - Upload hone ke baad aap chaho toh apne laptop se `Job_Sniper_Agent/` folder delete bhi kar sakte hain—ab sab kuchh cloud par chalega.
3. **Telegram Secrets Add Karein:**
   - GitHub Repo mein **Settings > Secrets and variables > Actions > New repository secret** par jayein aur yeh 2 secrets add karein:
     - `TELEGRAM_BOT_TOKEN` (Jo `@BotFather` se mila tha)
     - `TELEGRAM_CHAT_ID` (Jo `@userinfobot` se mila tha)
4. **Workflow Permissions On Karein:**
   - GitHub Repo mein **Settings > Actions > General > Workflow permissions** mein jakar **Read and write permissions** select karein aur **Save** dabayein (taaki `seen_jobs.json` cloud par auto-update ho sake).

---

## Step 4: Har 30 Minute Mein Exact Run Kaise Karwayein? (8 Ghante Delay Fix)

GitHub ka apna cron timer load ki wajah se 6–8 ghante late chalta hai. Isliye **cron-job.org** (100% Free) se GitHub ko har 30 minute mein trigger karein:

1. **GitHub Personal Access Token (PAT) Banayein:**
   - GitHub Profile Icon > **Settings > Developer settings > Personal access tokens > Fine-grained tokens > Generate new token**.
   - Sirf apni `job-sniper-agent` repo select karein aur **Repository permissions > Actions** ko **Read and write** set karke token copy kar lein.
2. **cron-job.org Set Karein:**
   - [cron-job.org](https://cron-job.org) par free account banayein aur **Create cronjob** dabayein:
     - **URL:** `https://api.github.com/repos/YOUR_GITHUB_USERNAME/YOUR_REPO_NAME/actions/workflows/job_sniper.yml/dispatches`
     - **Execution schedule:** Every **30 minutes**
     - **Advanced > Request Method:** `POST`
     - **Headers:**
       - `Authorization`: `Bearer YOUR_GITHUB_PAT_TOKEN`
       - `Accept`: `application/vnd.github+json`
     - **Request Body:** `{"ref":"main"}`
3. **Test Run:**
   - **Test Run** par click karein. 5 second ke andar aapke GitHub Actions tab mein workflow start ho jayega aur 2–3 minute mein aapke Telegram par fresh jobs aani shuru ho jayengi!