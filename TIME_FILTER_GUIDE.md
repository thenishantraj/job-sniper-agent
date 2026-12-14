# Time Filter & Auto-Trigger Guide — Job Sniper Agent

This guide explains:
1. How to change the **`max_hours_old`** time window (e.g., `6` hours, `48` hours, `120` hours / 5 days, `240` hours / 10 days) across **all portals including Workday**.
2. Why automatic 30-minute triggers sometimes don't fire or don't send Telegram messages, and how to fix **`cron-job.org`** so it triggers reliably every 30 minutes.

---

## Part 1: Single Master Time Control (`max_hours_old`)

You only need to edit **ONE** number in **`profile_config.json`** (Line 2):
```json
{
  "max_hours_old": 6,
  "name": "Nishant Raj",
```

- **Normal hourly/30-min runs:** `"max_hours_old": 6`
- **Last 2 days (48 hours):** `"max_hours_old": 48`
- **Last 5 days (120 hours):** `"max_hours_old": 120`
- **Last 10 days (240 hours):** `"max_hours_old": 240`

*(Note: Workday uses `max(max_hours_old, 48)`, so if you set `120` or `240`, Workday also searches 120 or 240 hours!)*

### How to Run a 5-Day or 10-Day Backfill on GitHub
1. Open **`profile_config.json`** on GitHub → click **Edit (✏️)**.
2. Change **Line 2** (`"max_hours_old": 6,`) to `120` (5 days) or `240` (10 days) → **Commit changes**.
3. Go to **Actions → Cloud Job Sniper Agent → Run workflow**.
4. Once finished, edit **`profile_config.json`** Line 2 back to `6` for normal automated runs.

---

## Part 2: Why 30-Minute Auto-Trigger Isn't Sending Alerts (And How to Fix It)

### Reason 1: GitHub's Built-in `cron` Delays (1–6 Hours)
GitHub Actions `schedule: cron` on free runners is **not exact**—it routinely delays by 30 minutes to several hours during peak load.

### Reason 2: `New matches: 0` Means Silent Success
Even when an automatic run succeeds, if all matching jobs were already sent in an earlier run (`seen_jobs.json`), **zero Telegram alerts are sent**. Check the **Actions** tab to see if `Scheduled` or `API` runs actually executed.

### Reason 3: `cron-job.org` Setup Checklist (For Exact 30-Minute Runs)
If you set up **cron-job.org** and it is not triggering GitHub Actions, verify every single field below:

1. **URL (Exact):**
   `https://api.github.com/repos/thenishantraj/job-sniper-agent/actions/workflows/job_sniper.yml/dispatches`
2. **Request Method:** **`POST`** *(Must be POST, not GET!)*
3. **Request Body:**
   ```json
   {"ref":"main"}
   ```
4. **Headers:**
   - `Authorization`: `Bearer YOUR_GITHUB_PAT_TOKEN`
   - `Accept`: `application/vnd.github+json`
   - `Content-Type`: `application/json`
   - `User-Agent`: `cron-job-org` *(GitHub API rejects requests without a User-Agent!)*
5. **GitHub PAT Permission:**
   - Must be a **Fine-grained Personal Access Token** for `job-sniper-agent` with **Actions: Read and write** permission.
6. **Check cron-job.org Execution History:**
   - It must return **HTTP `204 No Content`** (success). If it returned `401`, `403`, `404`, or `422` 5 times in a row, `cron-job.org` automatically **disables** the cronjob—re-enable it after fixing the headers/token!
