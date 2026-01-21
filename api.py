from fastapi import FastAPI, UploadFile, File, HTTPException, Request
import tempfile
import shutil
import os
from time import time
from collections import defaultdict

from law_pdf_extractor import LawPDFExtractor

# ---------------- RATE LIMIT (TEST MODE) ----------------

RATE_LIMIT = 3        # requests
WINDOW_SECONDS = 180   # seconds
request_log = defaultdict(list)


def is_allowed(ip: str) -> bool:
    now = time()

    # Remove old requests
    request_log[ip] = [
        t for t in request_log[ip]
        if now - t < WINDOW_SECONDS
    ]

    if len(request_log[ip]) >= RATE_LIMIT:
        return False

    request_log[ip].append(now)
    return True


# ---------------- APP ----------------

app = FastAPI(
    title="Law PDF Extractor API",
    description="Extracts structured legal data from Indian law PDFs",
    version="1.0"
)

extractor = LawPDFExtractor()


# ---------------- ENDPOINT ----------------

@app.post("/extract")
async def extract_law_pdf(
    request: Request,
    file: UploadFile = File(...)
):
    # Validate file
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    # Rate limit
    ip = request.client.host
    if not is_allowed(ip):
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded (test mode)"
        )

    temp_path = None

    try:
        # Save uploaded PDF
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            shutil.copyfileobj(file.file, tmp)
            temp_path = tmp.name

        # Run extraction
        data = extractor.extract_from_pdf(temp_path)

        return {
            "filename": file.filename,
            "total_items": len(data),
            "data": data
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
