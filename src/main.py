"""Main CLI entry point for generating (and optionally uploading) Mandarin History Shorts."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

from src.config import OUTPUT_DIR, TTS_VOICE, YOUTUBE_PRIVACY_STATUS, ensure_directories
from src.script_generator import get_episode_for_run, mark_episode_generated
from src.tts_engine import synthesize_scene_audio
from src.video_renderer import render_short_video
from src.visual_fetcher import get_scene_background
from src.youtube_uploader import build_youtube_description, has_youtube_credentials, upload_short_to_youtube


def load_dotenv_if_present() -> None:
    """Load simple KEY=VALUE lines from .env in project root without extra dependencies."""
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip().strip('"').strip("'")
        os.environ.setdefault(key, val)


def produce_one_short(
    episode_number: int | None = None,
    force_ai: bool = False,
    upload: bool = False,
    privacy: str = YOUTUBE_PRIVACY_STATUS,
    voice: str = TTS_VOICE,
    keep_temp: bool = False,
) -> Path:
    ensure_directories()
    episode, curriculum_idx = get_episode_for_run(episode_number=episode_number, force_ai=force_ai)
    ep_num = int(episode["episode"])
    slug = episode["year_short"].replace(" ", "_")

    print(f"\n=== Generating Episode {ep_num:02d}: {episode['title']} ===")
    work_dir = OUTPUT_DIR / f"_work_ep{ep_num:02d}"
    if work_dir.exists():
        shutil.rmtree(work_dir)
    work_dir.mkdir(parents=True, exist_ok=True)

    scene_assets = []
    for idx, scene in enumerate(episode["scenes"]):
        print(f"  [Scene {idx + 1}/{len(episode['scenes'])}] TTS + Visual: {scene['key_label']}")
        audio_path = work_dir / f"voice_{idx:02d}.mp3"
        duration = synthesize_scene_audio(scene["narration"], audio_path, voice=voice)
        bg_path = get_scene_background(scene, episode, idx)
        scene_assets.append(
            {
                "scene": scene,
                "audio_path": audio_path,
                "duration": duration,
                "bg_path": bg_path,
            }
        )

    output_mp4 = OUTPUT_DIR / f"History101_EP{ep_num:02d}_{slug}.mp4"
    print(f"  [Render] Assembling 1080x1920 Short -> {output_mp4.name}")
    render_short_video(
        episode=episode,
        scene_assets=scene_assets,
        output_mp4=output_mp4,
        work_dir=work_dir,
    )

    # Write ready-to-paste YouTube metadata alongside the MP4
    meta_path = OUTPUT_DIR / f"History101_EP{ep_num:02d}_{slug}.metadata.json"
    meta_payload = {
        "episode": ep_num,
        "title": episode["title"],
        "description": build_youtube_description(episode),
        "tags": episode.get("tags", []),
        "video_file": output_mp4.name,
    }
    meta_path.write_text(json.dumps(meta_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    video_id: str | None = None
    if upload:
        if has_youtube_credentials():
            video_id = upload_short_to_youtube(output_mp4, episode, privacy_status=privacy)
        else:
            print("  [YouTube] Skipped upload: YouTube credentials not set yet (MP4 saved locally).")

    mark_episode_generated(curriculum_idx, ep_num, str(output_mp4.name), video_id)

    if not keep_temp and work_dir.exists():
        shutil.rmtree(work_dir, ignore_errors=True)

    print(f"=== Done! Saved: {output_mp4} ===\n")
    return output_mp4


def main() -> None:
    load_dotenv_if_present()

    parser = argparse.ArgumentParser(description="History 101 Mandarin YouTube Shorts Automation")
    parser.add_argument("--episode", type=int, default=None, help="Generate a specific episode number (e.g. 1)")
    parser.add_argument("--count", type=int, default=1, help="How many consecutive Shorts to generate (e.g. 3)")
    parser.add_argument("--use-ai", action="store_true", help="Force generating brand-new episode via Gemini/Groq")
    parser.add_argument("--upload", action="store_true", help="Upload generated Short(s) to YouTube")
    parser.add_argument("--privacy", default=YOUTUBE_PRIVACY_STATUS, choices=["private", "unlisted", "public"])
    parser.add_argument("--voice", default=TTS_VOICE, help="edge-tts Mandarin voice name")
    parser.add_argument("--keep-temp", action="store_true", help="Keep intermediate render files")
    args = parser.parse_args()

    for i in range(args.count):
        ep = args.episode if (args.episode is not None and i == 0) else None
        produce_one_short(
            episode_number=ep,
            force_ai=args.use_ai,
            upload=args.upload,
            privacy=args.privacy,
            voice=args.voice,
            keep_temp=args.keep_temp,
        )


if __name__ == "__main__":
    main()
