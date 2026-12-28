"""Configuration loader for History 101 Mandarin YouTube Shorts generator."""

from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
ASSETS_DIR = PROJECT_ROOT / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
CACHE_DIR = PROJECT_ROOT / "cache"
OUTPUT_DIR = PROJECT_ROOT / "output"

CURRICULUM_FILE = DATA_DIR / "curriculum.json"
STATE_FILE = DATA_DIR / "state.json"

# Video format (YouTube Shorts 9:16 Full HD)
VIDEO_WIDTH = 1080
VIDEO_HEIGHT = 1920
VIDEO_FPS = 30

# Free Mandarin neural voices via edge-tts:
# - zh-CN-YunjianNeural  (Deep documentary male - great for history)
# - zh-CN-YunxiNeural    (Warm engaging male)
# - zh-CN-XiaoxiaoNeural (Clear expressive female)
# - zh-TW-YunJheNeural   (Taiwan Mandarin male)
TTS_VOICE = os.getenv("TTS_VOICE", "zh-CN-YunjianNeural")
TTS_RATE = os.getenv("TTS_RATE", "+6%")
TTS_PITCH = os.getenv("TTS_PITCH", "+0Hz")

# Optional free-tier LLM API keys for infinite episode generation
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# Optional free Pexels API key for extra stock visuals
PEXELS_API_KEY = os.getenv("PEXELS_API_KEY", "").strip()

# Audio ambience
ENABLE_AMBIENT_PAD = os.getenv("ENABLE_AMBIENT_PAD", "true").lower() == "true"
MUSIC_VOLUME = float(os.getenv("MUSIC_VOLUME", "0.10"))

# YouTube upload defaults
YOUTUBE_PRIVACY_STATUS = os.getenv("YOUTUBE_PRIVACY_STATUS", "private")  # private | unlisted | public
YOUTUBE_CATEGORY_ID = os.getenv("YOUTUBE_CATEGORY_ID", "27")  # 27 = Education


def find_cjk_font(bold: bool = True) -> str:
    """Locate a crisp Chinese-capable font on Windows, macOS, or Linux."""
    env_font = os.getenv("CJK_FONT_PATH", "").strip()
    if env_font and Path(env_font).exists():
        return env_font

    if bold:
        candidates = [
            # Linux Noto CJK (Ubuntu / GitHub Actions)
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/noto-cjk/NotoSerifCJK-Bold.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            # Windows (C:\History 101)
            r"C:\Windows\Fonts\msyhbd.ttc",
            r"C:\Windows\Fonts\simhei.ttf",
            r"C:\Windows\Fonts\msyh.ttc",
            # macOS
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ]
    else:
        candidates = [
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            r"C:\Windows\Fonts\msyh.ttc",
            r"C:\Windows\Fonts\simsun.ttc",
            "/System/Library/Fonts/PingFang.ttc",
        ]

    for path in candidates:
        if Path(path).exists():
            return path

    raise FileNotFoundError(
        "No Chinese font found. On Linux install 'fonts-noto-cjk'; "
        "on Windows ensure Microsoft YaHei (msyhbd.ttc) exists or set CJK_FONT_PATH."
    )


def ensure_directories() -> None:
    """Create runtime directories if missing."""
    for d in (DATA_DIR, ASSETS_DIR, MUSIC_DIR, CACHE_DIR, OUTPUT_DIR):
        d.mkdir(parents=True, exist_ok=True)
