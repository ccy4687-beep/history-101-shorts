"""FFmpeg + Pillow 1080x1920 vertical YouTube Shorts renderer with Mandarin subtitles & Ken Burns motion."""

from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from src.config import (
    ENABLE_AMBIENT_PAD,
    MUSIC_DIR,
    MUSIC_VOLUME,
    VIDEO_FPS,
    VIDEO_HEIGHT,
    VIDEO_WIDTH,
    find_cjk_font,
)


def _wrap_cjk_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> list[str]:
    """Wrap Chinese/mixed text cleanly into lines that fit max_width pixels."""
    lines: list[str] = []
    current = ""
    for ch in text:
        trial = current + ch
        bbox = draw.textbbox((0, 0), trial, font=font)
        if (bbox[2] - bbox[0]) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = ch
    if current:
        lines.append(current)
    return lines


def _create_scene_overlay_png(
    episode: dict[str, Any],
    scene: dict[str, Any],
    scene_idx: int,
    total_scenes: int,
    out_png: Path,
) -> None:
    """Render a transparent 1080x1920 HUD + Mandarin subtitle overlay PNG via Pillow."""
    overlay = Image.new("RGBA", (VIDEO_WIDTH, VIDEO_HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Top and bottom dark cinematic gradients for legibility on mobile Shorts
    top_grad_h = 360
    for y in range(top_grad_h):
        alpha = int(205 * (1.0 - y / top_grad_h) ** 1.3)
        draw.line([(0, y), (VIDEO_WIDTH, y)], fill=(8, 7, 6, alpha))

    bot_grad_h = 680
    for i in range(bot_grad_h):
        y = VIDEO_HEIGHT - bot_grad_h + i
        alpha = int(235 * (i / bot_grad_h) ** 1.2)
        draw.line([(0, y), (VIDEO_WIDTH, y)], fill=(8, 7, 6, alpha))

    bold_font_path = find_cjk_font(bold=True)
    reg_font_path = find_cjk_font(bold=False)

    ep_font = ImageFont.truetype(bold_font_path, 34)
    year_font = ImageFont.truetype(bold_font_path, 66)
    era_font = ImageFont.truetype(reg_font_path, 34)
    label_font = ImageFont.truetype(bold_font_path, 40)
    sub_font = ImageFont.truetype(bold_font_path, 58)

    gold = (232, 192, 108, 255)
    cream = (245, 238, 224, 255)

    # Top progress bar (scenes progress)
    bar_margin = 70
    bar_y = 66
    bar_w = VIDEO_WIDTH - 2 * bar_margin
    seg_gap = 12
    seg_w = (bar_w - seg_gap * (total_scenes - 1)) / total_scenes
    for idx in range(total_scenes):
        x1 = int(bar_margin + idx * (seg_w + seg_gap))
        x2 = int(x1 + seg_w)
        fill = gold if idx <= scene_idx else (255, 255, 255, 70)
        draw.rounded_rectangle([x1, bar_y, x2, bar_y + 8], radius=4, fill=fill)

    # Episode pill badge (top-left)
    ep_text = f"History 101 · 世界史 第 {int(episode['episode']):02d} 集"
    ep_bbox = draw.textbbox((0, 0), ep_text, font=ep_font)
    ep_w = ep_bbox[2] - ep_bbox[0]
    ep_h = ep_bbox[3] - ep_bbox[1]
    pill_y1, pill_y2 = 100, 158
    draw.rounded_rectangle(
        [70, pill_y1, 70 + ep_w + 44, pill_y2],
        radius=28,
        fill=(24, 20, 15, 215),
        outline=gold,
        width=2,
    )
    ep_text_y = pill_y1 + (pill_y2 - pill_y1 - ep_h) // 2 - ep_bbox[1]
    draw.text((92, ep_text_y), ep_text, font=ep_font, fill=gold)

    # Prominent chronological Year header
    year_text = episode["year_label"]
    yb = draw.textbbox((0, 0), year_text, font=year_font)
    yw = yb[2] - yb[0]
    draw.text(
        ((VIDEO_WIDTH - yw) // 2, 182),
        year_text,
        font=year_font,
        fill=(255, 248, 225, 255),
        stroke_width=3,
        stroke_fill=(10, 8, 6, 230),
    )

    era_text = f"{episode['era']}  |  {episode['region']}"
    eb = draw.textbbox((0, 0), era_text, font=era_font)
    ew = eb[2] - eb[0]
    draw.text(((VIDEO_WIDTH - ew) // 2, 266), era_text, font=era_font, fill=cream)

    # Key highlight pill above subtitles (kept above YouTube Shorts bottom UI safe zone)
    key_label = scene.get("key_label", "")
    if key_label:
        kb = draw.textbbox((0, 0), key_label, font=label_font)
        kw = kb[2] - kb[0]
        kh = kb[3] - kb[1]
        kx = (VIDEO_WIDTH - kw) // 2
        ky1, ky2 = 1280, 1348
        draw.rounded_rectangle(
            [kx - 30, ky1, kx + kw + 30, ky2],
            radius=22,
            fill=(218, 165, 68, 240),
        )
        k_text_y = ky1 + (ky2 - ky1 - kh) // 2 - kb[1]
        draw.text((kx, k_text_y), key_label, font=label_font, fill=(18, 14, 10, 255))

    # Crisp bold Mandarin subtitles (safe zone: y ~ 1390..1650, clear of Shorts buttons & bottom description)
    narration = scene["narration"]
    max_sub_width = VIDEO_WIDTH - 190  # Leave right-side margin for YouTube Shorts like/comment icons
    lines = _wrap_cjk_text(narration, sub_font, max_sub_width, draw)

    line_height = 76
    start_y = 1405
    for i, line in enumerate(lines[:4]):
        lb = draw.textbbox((0, 0), line, font=sub_font)
        lw = lb[2] - lb[0]
        lx = max(65, (VIDEO_WIDTH - 60 - lw) // 2)
        ly = start_y + i * line_height
        # Subtle backing box for readability
        draw.rounded_rectangle(
            [lx - 18, ly - 6, lx + lw + 18, ly + 66],
            radius=12,
            fill=(10, 9, 8, 155),
        )
        draw.text(
            (lx, ly),
            line,
            font=sub_font,
            fill=(255, 255, 255, 255),
            stroke_width=4,
            stroke_fill=(0, 0, 0, 240),
        )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    overlay.save(out_png, format="PNG")


def _find_music_track() -> Path | None:
    if not MUSIC_DIR.exists():
        return None
    for ext in ("*.mp3", "*.wav", "*.m4a", "*.ogg"):
        files = sorted(MUSIC_DIR.glob(ext))
        if files:
            return files[0]
    return None


def _run_ffmpeg(args: list[str]) -> None:
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args]
    subprocess.run(cmd, check=True)


def render_short_video(
    episode: dict[str, Any],
    scene_assets: list[dict[str, Any]],
    output_mp4: Path,
    work_dir: Path,
) -> Path:
    """Render each scene with smooth Ken Burns zoom + Mandarin HUD overlay, concat, and mix audio."""
    work_dir.mkdir(parents=True, exist_ok=True)
    output_mp4.parent.mkdir(parents=True, exist_ok=True)

    scene_clips: list[Path] = []
    total_scenes = len(scene_assets)
    total_duration = 0.0

    for idx, asset in enumerate(scene_assets):
        bg_path: Path = asset["bg_path"]
        audio_path: Path = asset["audio_path"]
        duration: float = float(asset["duration"]) + 0.35  # Small breathing room between sentences
        total_duration += duration

        overlay_png = work_dir / f"overlay_{idx:02d}.png"
        _create_scene_overlay_png(
            episode=episode,
            scene=asset["scene"],
            scene_idx=idx,
            total_scenes=total_scenes,
            out_png=overlay_png,
        )

        clip_mp4 = work_dir / f"scene_{idx:02d}.mp4"
        frames = max(1, int(math.ceil(duration * VIDEO_FPS)))

        # Alternate subtle zoom-in and zoom-out for smooth documentary feel
        if idx % 2 == 0:
            zoom_expr = f"1.0+0.07*(on/{frames})"
        else:
            zoom_expr = f"1.07-0.07*(on/{frames})"

        filter_complex = (
            f"[0:v]scale=1200:2134:force_original_aspect_ratio=increase,"
            f"crop=1200:2134,"
            f"zoompan=z='{zoom_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':"
            f"d={frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS},"
            f"format=rgba[bg];"
            f"[bg][1:v]overlay=0:0:shortest=1,format=yuv420p[vout]"
        )

        _run_ffmpeg(
            [
                "-loop",
                "1",
                "-i",
                str(bg_path),
                "-loop",
                "1",
                "-i",
                str(overlay_png),
                "-i",
                str(audio_path),
                "-filter_complex",
                filter_complex,
                "-map",
                "[vout]",
                "-map",
                "2:a",
                "-t",
                f"{duration:.2f}",
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "21",
                "-c:a",
                "aac",
                "-b:a",
                "160k",
                "-ar",
                "44100",
                "-ac",
                "2",
                "-af",
                "apad=pad_dur=0.35",
                str(clip_mp4),
            ]
        )
        scene_clips.append(clip_mp4)

    # Concatenate all scene clips seamlessly
    concat_file = work_dir / "concat.txt"
    concat_lines = [f"file '{clip.resolve().as_posix()}'" for clip in scene_clips]
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    stitched_mp4 = work_dir / "stitched.mp4"
    _run_ffmpeg(
        [
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_file),
            "-c",
            "copy",
            str(stitched_mp4),
        ]
    )

    # Mix optional royalty-free music (from assets/music/) OR gentle documentary ambient pad
    music_track = _find_music_track()
    if music_track is not None:
        _run_ffmpeg(
            [
                "-i",
                str(stitched_mp4),
                "-stream_loop",
                "-1",
                "-i",
                str(music_track),
                "-filter_complex",
                (
                    f"[1:a]volume={MUSIC_VOLUME},afade=t=in:st=0:d=1.2,"
                    f"afade=t=out:st={max(0.0, total_duration - 1.5):.2f}:d=1.5[bg];"
                    f"[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
                ),
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(output_mp4),
            ]
        )
    elif ENABLE_AMBIENT_PAD:
        # Synthesize a warm, low documentary drone (D2 + A2 + F#3 soft harmonics)
        pad_expr = (
            "0.045*sin(2*PI*73.42*t)+0.030*sin(2*PI*110.00*t)"
            "+0.018*sin(2*PI*146.83*t)+0.010*sin(2*PI*220.00*t)*(0.7+0.3*sin(2*PI*0.18*t))"
        )
        _run_ffmpeg(
            [
                "-i",
                str(stitched_mp4),
                "-f",
                "lavfi",
                "-t",
                f"{total_duration + 0.5:.2f}",
                "-i",
                f"aevalsrc='{pad_expr}':s=44100:c=stereo",
                "-filter_complex",
                (
                    f"[1:a]lowpass=f=420,afade=t=in:st=0:d=1.2,"
                    f"afade=t=out:st={max(0.0, total_duration - 1.5):.2f}:d=1.5[bg];"
                    f"[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[aout]"
                ),
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(output_mp4),
            ]
        )
    else:
        _run_ffmpeg(["-i", str(stitched_mp4), "-c", "copy", "-movflags", "+faststart", str(output_mp4)])

    return output_mp4
