# IsoFlow AI

Frontend-only prototype for CADWorx 3D DWG to cleaned piping isometric PDF automation.

## Run locally

Requires Node.js 18+ (Node.js 22 or newer recommended) and npm.

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite (normally http://localhost:5173).

```sh
npm run build
npm run preview
```

The `npm run build` command creates the `dist/` static release (not tracked in Git). Serve it over HTTP; do not open its HTML via file://. You can alternatively run `python -m http.server 8080 --directory dist`.

## Pages

Dashboard, New project, Processing workspace, Drawing comparison, Final output, Project history, Rule management, Settings. The dashboard uses a four-step Upload → Process → Review → Download interface. There is no CAD viewer.

## What is real vs simulated?

- The file chooser and drag/drop work. Only the name, extension and nonzero file size are checked; file content is not validated, read, uploaded or processed.
- A project is created locally and passes through six timed, simulated processing stages. A running job becomes a draft if the browser is refreshed; it may be restarted.
- The two fictional sample PDFs and their PNG previews are bundled in `public/`. They are not extracted from uploaded drawings and are not suitable for engineering use. The download is the bundled cleaned sample PDF.
- Project history, preferences, and saved planning notes use browser localStorage; clear site storage to reset the demo.
- CAD, Gemini, cleaning rules, and engineering validation are not implemented. Rule categories are planning placeholders, not approved rules.
- Layout uses React, TypeScript, Vite, Tailwind CSS and Lucide React; navigation is hash-based so static hosting works without server routing.

## Source

- `src/App.tsx`: pages, local state, navigation, simulation
- `src/styles.css`: Tailwind-based responsive design
- `public/`: sample documents and previews
- `scripts/generate_demo.py`: optional reproducible synthetic PDF generation (requires reportlab and PyMuPDF)
- `scripts/smoke_test.py`: optional browser workflow smoke test (requires Python Playwright and installed Chromium; set CHROMIUM_PATH and ISOFLOW_TEST_URL as needed)

## Future backend handoff

Replace the mock processing state with a DWG upload API, background job status events, validated raw/cleaned PDF URLs, and persisted project data. Implement only verified engineering rules after the reference PDF review.
