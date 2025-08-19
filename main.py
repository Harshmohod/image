from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from typing import Dict, Any
import os

from .utils.image_analyzer import analyze_image, is_image_file
from .utils.video_analyzer import analyze_video, is_video_file


app = FastAPI(title="AI Media Verifier", version="0.1.0")

# Allow same-origin and local testing; adjust as needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)) -> Dict[str, Any]:
    if file is None:
        raise HTTPException(status_code=400, detail="No file provided")

    content_type = file.content_type or ""
    filename = file.filename or "upload"
    raw_bytes = await file.read()

    if not raw_bytes:
        raise HTTPException(status_code=400, detail="Empty file uploaded")

    try:
        if is_image_file(content_type=content_type, filename=filename):
            result = analyze_image(file_bytes=raw_bytes, filename=filename, content_type=content_type)
        elif is_video_file(content_type=content_type, filename=filename):
            result = analyze_video(file_bytes=raw_bytes, filename=filename, content_type=content_type)
        else:
            # Heuristic: try image first, then video
            try:
                result = analyze_image(file_bytes=raw_bytes, filename=filename, content_type=content_type)
            except Exception:
                result = analyze_video(file_bytes=raw_bytes, filename=filename, content_type=content_type)

        return JSONResponse(content=result)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {exc}")


