## AI Media Verifier (Image/Video)

This is a minimal web app that lets users upload images or videos and returns:

- Whether the file looks edited/manipulated (simple ELA signal for images)
- Basic AI-generated likelihood (optional external API integration)
- Rich metadata details:
  - For images: EXIF, camera model, software tags
  - For videos: codec, duration, dimensions, bitrate (via ffprobe if available)

### Tech stack
- Backend: FastAPI (Python)
- Frontend: Static HTML/CSS/JS

### Prerequisites
- Python 3.9+
- Optional (for video details): FFmpeg/ffprobe installed and on PATH
  - Windows: download from `https://ffmpeg.org/download.html` and add to PATH

### Setup
```bash
python -m venv .venv
.\.venv\Scripts\activate  # On Windows PowerShell
pip install -r requirements.txt
```

Optional: set an API key for an external AI-generated detector (Hive Moderation example). Create a `.env` file or set an environment variable:
```
HIVE_API_KEY=your_hive_api_key
```

If you do not set an API key, the AI detection step will be skipped with a note in the response.

### Run the app
```bash
.\.venv\Scripts\activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open the UI at: `http://localhost:8000/`

### API
`POST /api/analyze`

Multipart form with field name `file` (single image or video). Returns JSON including:
- `mediaType`: `image` or `video`
- `exif` (images)
- `videoMeta` (videos)
- `editingSignals`: simple image ELA score (0-100), higher often means more edits
- `aiGenerated`: `{ enabled, vendor, score, label, reason }` when configured

### Notes & Limitations
- Determining "AI-customized" vs "original" is a hard research problem. This app provides:
  - Metadata clues (camera/software tags)
  - A lightweight ELA-based manipulation signal for images
  - Optional external detector integration for better accuracy
- Filter detection is not standardized across apps; we surface `Software`/`ProcessingSoftware`/XMP tags when present.


