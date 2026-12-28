"""100% free Mandarin neural TTS engine using Microsoft edge-tts."""

from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path

import edge_tts

from src.config import TTS_PITCH, TTS_RATE, TTS_VOICE


def probe_audio_duration(audio_path: Path) -> float:
    """Return exact duration of an audio file in seconds via ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_path),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)


async def _synthesize_edge_tts(text: str, out_path: Path, voice: str, rate: str, pitch: str) -> None:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
    await communicate.save(str(out_path))


def synthesize_scene_audio(
    text: str,
    out_path: Path,
    voice: str = TTS_VOICE,
    rate: str = TTS_RATE,
    pitch: str = TTS_PITCH,
) -> float:
    """Generate a Mandarin MP3 narration clip for one scene and return its duration in seconds."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    asyncio.run(_synthesize_edge_tts(text=text, out_path=out_path, voice=voice, rate=rate, pitch=pitch))
    return probe_audio_duration(out_path)
