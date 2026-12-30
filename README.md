# IsoFlow AI

A hybrid piping isometric review workflow (FastAPI + React + LangGraph). Accepts a raw isometric PDF, or DWG through an explicitly configured CAD adapter. Generates a real, source-derived **review PDF**, not a construction-approved drawing.

## Run locally

Python 3.11+ and Node 22 recommended. Install Tesseract OCR separately (e.g. apt install tesseract-ocr on Ubuntu; put Tesseract on PATH on Windows). OCR is optional and automatic stamp removal is disabled if OCR is not available.

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
npm ci
# Copy .env.example to .env if configuring options.
npm run build
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Visit http://localhost:8000 (built frontend and API on one origin).
Swagger API: http://localhost:8000/docs.

For hot-reload frontend development, keep backend on port 8000 and run `npm run dev` in a separate terminal. Visit http://localhost:5173; Vite proxies /api to FastAPI. The production build uses relative /api routes; no client-side localhost dependency.

## Configure Gemini and optional reference examples

Copy .env.example to .env; configure GEMINI_API_KEY, GEMINI_MODEL and ISOFLOW_ALLOW_CLOUD_AI=1 only after confirming permission to transmit drawings to Google. Without them, the local pipeline still runs. No key belongs in frontend code or Git. Live API calls require your key and quota; AI produces review proposals only.

The small sample-derived policy library is in backend/rules.py. For reference retrieval, set ISOFLOW_REFERENCE_DIR to a private folder of approved three-page PDFs (page 1 raw, page 2 edited). Set ISOFLOW_ALLOW_CLOUD_REFERENCES=1 only if these documents may be sent to Gemini. Retrieval selects up to two structurally similar examples and skips exact raster matches of the input. It is lightweight heuristic retrieval, not embeddings or model training; it does not guarantee related drawings are excluded. Use separated holdout line families for evaluation. No reference PDF is bundled or committed.

## Processing

1. Validate signatures, limits and format; save a private project.
2. Extract page 1, or require an adapter that produces a raw isometric PDF.
3. Analyze vector paths, embedded text, and OCR of the header. Optionally ask Gemini for structured, sample-informed proposals.
4. Execute a guarded local presentation rule: remove a verified, isolated extraction stamp. Compare the before/after raster outside the removal area and check embedded text. If uncertain, preserve the original.
5. Check page dimensions and generate a report of unresolved engineering policies.
6. Generate review PDF with an explicit banner outside the source drawing area. Compare, download, or delete the project.

LangGraph orchestrates these stages; only the analysis step needs an LLM. All jobs are serialized to avoid unsafe concurrent PyMuPDF calls. Jobs persist on disk and the browser tracks project IDs. A server restart marks unfinished jobs failed; upload again. Drafts are not automatically marked engineer-approved.

### Native DWG adapter contract

Set ISOFLOW_DWG_CONVERTER to an absolute executable path. The executable must accept two positional arguments: source .dwg and destination raw .pdf. It must export the correct CADWorx/ISOGEN drawing and its annotations, not a generic 3D screenshot. The application uses a bounded subprocess without shell expansion. No verified converter is bundled; the API returns 422 if one is absent. The original provided DWGs have not been semantically converted or validated. Export page 1 to PDF as the fallback.

### Important limitations

This is a partial engineering transformation engine, not a reproduction of the exact approved page 2. It does not yet implement geometry reconstruction, weld/arrow deletion, BOM edits, layout reflow, reference/dimension corrections or authoritative engineering data enrichment. It never copies a sample target as output. All such changes remain review proposals until verified CAD operations and project standards are available. Raster comparison is a presentation safeguard, not proof of engineering equivalence.

## Deployment

```sh
docker build -t isoflow .
docker run --rm -p 127.0.0.1:8000:8000 --env-file .env -v isoflow-data:/data isoflow
```

For a hosted private workspace, deploy the container on a server supporting Python and a persistent writable volume; configure HTTPS, an access password (username isoflow), upload/rate limits, backups and vendor-approved converter as needed. Use a **single worker** until durable multi-worker job orchestration is added. The optional password is a shared-workspace gate, not multi-tenant authentication. Do not expose the app publicly without authentication, TLS, resource limits and a privacy review. No hosted service is provisioned by pushing GitHub code.

## Tests

```sh
python scripts/api_test.py
python -m scripts.pipeline_test
pip install playwright
python -m playwright install chromium
python scripts/smoke_test.py
```

Run against a running app. Set ISOFLOW_TEST_URL for another origin, CHROMIUM_PATH for a system binary, and ISOFLOW_TEST_SAMPLES for a private folder of PDFs. Tests exercise upload errors, first-page extraction, download and browser actions. No live Gemini or actual DWG conversion is tested without credentials and a verified adapter.

## Verification of this revision

- Production TypeScript/Vite build passed.
- HTTP tests passed, including all ten private sample PDFs: four isolated stamp removals (#4–7), six preserved-source drafts.
- Offline Gemini contract test passed (mock response and network failure; no live model call).
- Browser upload, reload, status polling, preview, download, project history and deletion passed through both Vite and FastAPI production serving. All eight routes tested at widths 320, 390, 768, 1024, and 1440 pixels with no horizontal document overflow or uncaught page errors.
- Native DWG export, exact target-page reproduction, public hosting, and live Gemini access remain unverified or unfinished.
