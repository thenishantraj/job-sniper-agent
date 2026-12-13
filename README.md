# Job Sniper Agent (100% Cloud-Hosted on GitHub Actions + Telegram)

A lightweight, serverless job-hunting bot for **Nishant Raj** that runs automatically on **GitHub Actions** every 20 minutes—even when your laptop is turned off—and sends instant Telegram alerts for matching fresher/entry-level roles (`0-1 years`) across 49+ product companies (Greenhouse, Lever, Ashby) plus Remotive & Arbeitnow.

---

## Step 1: Create Your Telegram Bot & Get Your Chat ID

1. **Get `TELEGRAM_BOT_TOKEN`:**
   - Open Telegram and search for **`@BotFather`**.
   - Send `/newbot`, choose a name (e.g., `Nishant Job Sniper`) and a username ending in `bot` (e.g., `nishant_sniper_bot`).
   - Copy the **HTTP API Token** `@BotFather` gives you.
   - **Important:** Open your new bot's chat and click **Start** (or send `/start`) so it is allowed to message you!

2. **Get `TELEGRAM_CHAT_ID`:**
   - Search for **`@userinfobot`** in Telegram and send `/start`.
   - Copy the numeric **`Id`** (e.g., `123456789`).

---

## Step 2: Important GitHub Free Tier Tip (Public vs. Private Repo)

- Running every **20 minutes** (`*/20 * * * *`) executes ~2,160 runs/month (~2,160+ billed minutes).
- **Private Repo:** GitHub Free includes **2,000 free Actions minutes/month**, so 20-minute polling on a private repo will slightly exceed the free quota.
  - If you want a **Private** repo, edit `.github/workflows/job_sniper.yml` and change the cron to `'*/30 * * * *'` (~1,440 runs/month, safely under 2,000 mins).
- **Public Repo (Recommended for 20-min Free Tier):** Standard GitHub Actions minutes on **Public** repositories are **unlimited and free**.
  - **Are my Telegram keys safe in a public repo?** **Yes!** Never put your token in code. Store `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` inside **GitHub Encrypted Secrets** (`Settings → Secrets and variables → Actions`). GitHub encrypts them and masks them in all logs.

---

## Step 3: Push `Job_Sniper_Agent/` to GitHub & Activate

1. Create a new GitHub repository (e.g., `job-sniper-agent`, **Public** recommended).
2. Inside `Job_Sniper_Agent/`, push the files to GitHub:
   ```bash
   cd Job_Sniper_Agent
   git init
   git add .
   git commit -m "Initial commit: Cloud Job Sniper Agent"
   git branch -M main
   git remote add origin https://github.com/thenishantraj/job-sniper-agent.git
   git push -u origin main
   ```
3. On GitHub, go to your repository's **Settings → Secrets and variables → Actions → New repository secret**:
   - Add `TELEGRAM_BOT_TOKEN` = *(your BotFather token)*
   - Add `TELEGRAM_CHAT_ID` = *(your userinfobot numeric ID)*
4. Go to the **Actions** tab → click **Cloud Job Sniper Agent** → click **Run workflow** to test it immediately!
5. Once it's running in the cloud on GitHub, you can safely delete your local `Job_Sniper_Agent/` folder if you want zero local disk usage.

---

## Files Included
- `profile_config.json` — Your target roles, preferred locations, fresher experience level, and verified skills (excluding C++).
- `companies.json` — 49 product companies & startups using public Greenhouse, Lever, and Ashby ATS APIs.
- `sniper.py` — Polite, lightweight fetcher (`1.5s` delay), seniority filter, `0–100%` match scorer, `seen_jobs.json` deduplicator (capped at 1,500 IDs), and Telegram HTML alert sender.
- `seen_jobs.json` — Deduplication state automatically committed back by GitHub Actions.
- `requirements.txt` — Only `requests` and `beautifulsoup4`.
- `.github/workflows/job_sniper.yml` — Scheduled 20-minute runner + manual trigger.
