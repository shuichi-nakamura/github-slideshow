"""FastAPI backend: upload a melody-only MusicXML, get back a 3-part arrangement."""
from __future__ import annotations

import io

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from .harmonizer import HarmonizationError, harmonize_musicxml

app = FastAPI(title="MusicXML Harmonizer", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/api/harmonize")
async def harmonize(file: UploadFile) -> StreamingResponse:
    if not file.filename or not file.filename.lower().endswith((".xml", ".musicxml", ".mxl")):
        raise HTTPException(status_code=400, detail="Please upload a .musicxml or .xml file.")

    raw = await file.read()
    try:
        xml_text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail=f"Could not decode file as UTF-8: {exc}") from exc

    try:
        result = harmonize_musicxml(xml_text)
    except HarmonizationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    out_path = result.score.write("musicxml")
    with open(out_path, "rb") as f:
        out_bytes = f.read()

    headers = {
        "Content-Disposition": 'attachment; filename="harmonized.musicxml"',
        "X-Detected-Key": result.key_name,
        "X-Chord-Progression": ",".join(result.chord_symbols()),
        "Access-Control-Expose-Headers": "X-Detected-Key, X-Chord-Progression",
    }
    return StreamingResponse(io.BytesIO(out_bytes), media_type="application/vnd.recordare.musicxml+xml", headers=headers)
