"""Cross-platform FFmpeg engine for Clarity Video."""

from __future__ import annotations

import json
import shutil
import subprocess
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List


@dataclass(frozen=True)
class ExportProfile:
    key: str
    label: str
    width: int
    height: int
    crf: int
    maxrate: str
    bufsize: str
    audio_bitrate: str
    h264_level: str
    aq_strength: str
    sharpen: float = 0.0


PROFILES: Dict[str, ExportProfile] = {
    "whatsapp-safe": ExportProfile(
        "whatsapp-safe", "WhatsApp Safe HD", 720, 1280, 18,
        "4200k", "8400k", "128k", "3.1", "0.80",
    ),
    "whatsapp-max": ExportProfile(
        "whatsapp-max", "WhatsApp Maximum", 1080, 1920, 18,
        "8000k", "16000k", "160k", "4.1", "0.85",
    ),
    "instagram": ExportProfile(
        "instagram", "Instagram Story / Reel", 1080, 1920, 17,
        "12000k", "24000k", "160k", "4.1", "0.90", 0.05,
    ),
}

HDR_TRANSFERS = {"smpte2084", "arib-std-b67"}

def find_binary(name: str) -> str | None:
    detected = shutil.which(name)
    if detected:
        return detected

    common_locations = [
        Path("/usr/local/bin") / name,       # Intel Homebrew
        Path("/opt/homebrew/bin") / name,    # Apple Silicon Homebrew
        Path("/usr/bin") / name,
    ]

    for location in common_locations:
        if location.is_file():
            return str(location)

    return None

def dependencies_available() -> bool:
    return bool(find_binary("ffmpeg") and find_binary("ffprobe"))


def probe_video(path: str) -> Dict[str, Any]:
    result = subprocess.run(
        [
            find_binary("ffprobe") or "ffprobe", "-v", "error", "-select_streams", "v:0",
            "-show_entries",
            "stream=width,height,codec_name,r_frame_rate,color_transfer:format=duration,size",
            "-of", "json", path,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(result.stdout)
    stream = (payload.get("streams") or [{}])[0]
    fmt = payload.get("format") or {}
    return {
        "width": int(stream.get("width") or 0),
        "height": int(stream.get("height") or 0),
        "codec": stream.get("codec_name") or "unknown",
        "frame_rate": stream.get("r_frame_rate") or "unknown",
        "color_transfer": stream.get("color_transfer") or "unknown",
        "duration": float(fmt.get("duration") or 0),
        "size": int(fmt.get("size") or 0),
    }


def export_directory(create: bool = True) -> Path:
    path = Path.home() / "Documents" / "Clarity" / "Exports"
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def create_output_path(input_path: str, profile_key: str) -> Path:
    stem = Path(input_path).stem
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return export_directory(create=True) / f"{stem}-{profile_key}-{stamp}.mp4"


def video_filter(profile_key: str, color_transfer: str = "unknown") -> str:
    profile = PROFILES[profile_key]
    common = (
        f"scale={profile.width}:{profile.height}:"
        "force_original_aspect_ratio=decrease:flags=lanczos,"
        f"pad={profile.width}:{profile.height}:(ow-iw)/2:(oh-ih)/2:color=black,"
        "setsar=1,fps=30"
    )
    if profile.sharpen:
        common += f",unsharp=5:5:{profile.sharpen}:3:3:0"
    common += ",format=yuv420p"
    if color_transfer in HDR_TRANSFERS:
        return (
            "zscale=t=linear:npl=100,format=gbrpf32le,"
            "tonemap=tonemap=hable:desat=0,"
            "zscale=p=bt709:t=bt709:m=bt709:r=tv," + common
        )
    return common


def build_ffmpeg_command(
    input_path: str,
    output_path: str,
    profile_key: str,
    color_transfer: str = "unknown",
) -> List[str]:
    profile = PROFILES[profile_key]
    return [
        find_binary("ffmpeg") or "ffmpeg", "-hide_banner", "-y", "-i", input_path,
        "-map", "0:v:0", "-map", "0:a?", "-map_metadata", "-1",
        "-vf", video_filter(profile_key, color_transfer),
        "-c:v", "libx264", "-preset", "slow", "-crf", str(profile.crf),
        "-maxrate", profile.maxrate, "-bufsize", profile.bufsize,
        "-profile:v", "high", "-level:v", profile.h264_level,
        "-pix_fmt", "yuv420p", "-g", "60", "-keyint_min", "60",
        "-sc_threshold", "0",
        "-x264-params",
        f"aq-mode=3:aq-strength={profile.aq_strength}:deblock=-1,-1",
        "-c:a", "aac", "-b:a", profile.audio_bitrate, "-ar", "48000",
        "-movflags", "+faststart", output_path,
    ]
