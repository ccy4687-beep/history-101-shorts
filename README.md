# History 101 — 100% Free Mandarin Global History (BC → AD) YouTube Shorts Automation

Automatically generates **2 to 4 vertical 1080×1920 YouTube Shorts per day** teaching global history chronologically in **Mandarin (普通话)** — from **3100 BC** to the modern era — for **\$0/month** with **no watermarks**.

## What's Inside
- **18 starter chronological BC → AD episodes** (`data/curriculum.json`) ready to render immediately with **no API keys needed**
- **Infinite auto-expansion** using free **Google Gemini API** or **Groq API** once starter episodes finish
- **100% free Mandarin neural narration** (`edge-tts`, default `zh-CN-YunjianNeural` documentary male voice)
- **Real public-domain historical visuals** from Wikimedia Commons + automatic museum-style fallback cards
- **Crisp Chinese subtitles + era timeline bar + Ken Burns zoom + gentle documentary ambience** rendered via FFmpeg & Pillow
- **Two free automation options**:
  1. **Windows PC (`C:\History 101`)** — double-click `run_windows.bat` or schedule 3x/day via `scripts/setup_windows_scheduler.ps1`
  2. **GitHub Actions Cloud (Recommended)** — runs automatically 3x/day (adjustable 2–4x/day) even while your PC is turned off

---

## Quick Start on Windows (`C:\History 101`)

1. Extract/move all project files into `C:\History 101`.
2. Make sure [Python 3.11+](https://www.python.org/downloads/) is installed (check **"Add Python to PATH"**).
3. Double-click **`run_windows.bat`**.
   - It automatically checks/installs FFmpeg, creates `.venv`, installs Python packages, and renders Episode 1 into `C:\History 101\output\`.
4. To generate **3 Shorts right now**:
   ```cmd
   cd /d "C:\History 101"
   .venv\Scripts\python.exe -m src.main --count 3
   ```
5. *(Optional)* Add your own royalty-free background `.mp3` into `C:\History 101\assets\music\` — it will automatically loop softly under the narration!

---

## Step-by-Step: Free 2–4 Shorts/Day Cloud Automation (GitHub Actions)

1. Create a free GitHub repo (e.g., `history-101-shorts`) and push this folder to it.
2. Open your repo → **Actions** tab → enable workflows.
3. By default, `.github/workflows/daily_shorts.yml` runs **3 times/day** (09:00, 14:00, 20:00 Malaysia/UTC+8).
   - Edit the `cron:` line to adjust to 2, 3, or 4 runs/day.
4. *(Optional — Unlimited Episodes)* Add a free **`GEMINI_API_KEY`** ([Google AI Studio](https://aistudio.google.com/apikey)) or **`GROQ_API_KEY`** ([Groq Console](https://console.groq.com/keys)) in **Repo Settings → Secrets and variables → Actions**.
5. *(Optional — Auto-Upload to YouTube)*:
   - In Google Cloud Console, enable **YouTube Data API v3** and create an **OAuth Desktop Client ID**, saving it as `client_secret.json` in `C:\History 101`.
   - Run `python scripts/setup_youtube_oauth.py` once on your PC.
   - Add `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` to GitHub Secrets (or `.env` for local runs).
   - Uploads default to **`private`** so you can do a quick 30-second quality check & toggle **Altered/Synthetic content** disclosure if needed before clicking Publish.
