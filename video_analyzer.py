from typing import Dict, Any
import os
import json
import shutil
import subprocess
import tempfile


VIDEO_MIME_PREFIXES = ("video/")
VIDEO_FILE_EXTENSIONS = {
    ".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv", ".flv",
}


def is_video_file(content_type: str, filename: str) -> bool:
    content_type = (content_type or "").lower()
    name = (filename or "").lower()
    if content_type.startswith("video/"):
        return True
    for ext in VIDEO_FILE_EXTENSIONS:
        if name.endswith(ext):
            return True
    return False


def _ffprobe_available() -> bool:
    return shutil.which("ffprobe") is not None


def _ffprobe_metadata(path: str) -> Dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_name,codec_type,width,height,bit_rate,avg_frame_rate,tags",
        "-print_format",
        "json",
        path,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "ffprobe failed")
    return json.loads(proc.stdout or "{}")


def analyze_video(file_bytes: bytes, filename: str, content_type: str) -> Dict[str, Any]:
    tmp_path = None
    try:
        suffix = os.path.splitext(filename)[1] or ".bin"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(file_bytes)
            tmp_path = tmp.name

        video_meta: Dict[str, Any] = {
            "filesizeBytes": len(file_bytes),
            "filename": filename,
        }

        if _ffprobe_available():
            try:
                data = _ffprobe_metadata(tmp_path)
                format_info = data.get("format", {})
                streams = data.get("streams", [])
                # Prefer the video stream for dimensions and codec
                vstreams = [s for s in streams if s.get("codec_type") == "video"]
                v0 = vstreams[0] if vstreams else (streams[0] if streams else {})
                video_meta.update({
                    "durationSec": float(format_info.get("duration")) if format_info.get("duration") else None,
                    "container": format_info.get("format_name"),
                    "video": {
                        "codec": v0.get("codec_name"),
                        "width": v0.get("width"),
                        "height": v0.get("height"),
                        "bitrate": v0.get("bit_rate"),
                        "avgFrameRate": v0.get("avg_frame_rate"),
                        "tags": v0.get("tags", {}),
                    },
                })
                # Filter hint via encoder tag when present
                encoder = None
                try:
                    encoder = (v0.get("tags", {}) or {}).get("encoder")
                except Exception:
                    encoder = None
                if encoder:
                    video_meta["filterHint"] = encoder
            except Exception as e:
                video_meta["note"] = f"ffprobe failed to parse: {e}"
        else:
            video_meta["note"] = "ffprobe not found on PATH; install FFmpeg for detailed video metadata."

        result: Dict[str, Any] = {
            "mediaType": "video",
            "filename": filename,
            "contentType": content_type,
            "videoMeta": video_meta,
            "editingSignals": {
                # Video ELA-like analysis is non-trivial; placeholder only
            },
            "aiGenerated": {
                "enabled": False,
                "vendor": None,
                "score": None,
                "label": None,
                "reason": "External AI-generated detector not configured.",
            },
        }
        return result
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except Exception:
                pass


