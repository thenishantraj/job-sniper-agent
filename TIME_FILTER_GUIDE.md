# Time Filter Guide (`max_hours_old`) — Job Sniper Agent

This quick guide shows you how to control **how far back in time** the Job Sniper searches (e.g., last **6 hours**, **10 hours**, **24 hours**, or **48 hours / 2 days**).

---

## 1. Where to Change the Setting

Open **`profile_config.json`** in your GitHub repository (`thenishantraj/job-sniper-agent`).

Look at **Line 2** at the very top of the file:
```json
{
  "max_hours_old": 6,
  "name": "Nishant Raj",
```

- **Default (`6`):** Fetches jobs posted in the **last 6 hours** (best for normal automated hourly runs so you only get fresh openings).
- **Last 10 hours:** Change `6` to `10` → `"max_hours_old": 10,`
- **Last 24 hours (1 day):** Change `6` to `24` → `"max_hours_old": 24,`
- **Last 48 hours (2 days):** Change `6` to `48` → `"max_hours_old": 48,`

---

## 2. How to Run a Manual Catch-Up Scan on GitHub

1. On GitHub, open **`profile_config.json`** → click the **Edit (✏️)** icon.
2. Change **Line 2** (`"max_hours_old": 6,`) to `"max_hours_old": 24,` (or `48`).
3. Click **Commit changes...** to save.
4. Go to the **Actions** tab → click **Cloud Job Sniper Agent** → click **Run workflow** → **Run workflow**.
5. Within 1–2 minutes, all matching jobs from the last 24–48 hours will arrive on your Telegram!

---

## 3. Reset Back to `6` for Normal Automated Runs

Once your manual catch-up scan finishes:
1. Open **`profile_config.json`** again → click **Edit (✏️)**.
2. Change **Line 2** back to:
   ```json
   "max_hours_old": 6,
   ```
3. Click **Commit changes...**.

Now your scheduled hourly runs will stay fast, clean, and focused on the freshest openings!
