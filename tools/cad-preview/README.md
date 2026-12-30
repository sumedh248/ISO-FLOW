# Offline CADWorx preview test

Run from tools/cad-preview with Node 20+ and Python 3.12. Use trusted files locally. Install the project Python requirements first.

    npm ci --ignore-scripts
    python -m pip install ezdxf==1.4.5
    node convert.mjs "input.dwg" "test.dxf"
    python preview.py "preview.pdf" "test.dxf"

Use fresh output paths. For multiple pages pass additional DXF files after test.dxf. LibreDWG Web 0.10.4 converts DWG to DXF. The Python tool uses only proxy polygons and polylines and projects them into a PDF. It skips other data including curves and solids. The result is incomplete even when the command succeeds. Do not configure this tool as ISOFLOW_DWG_CONVERTER. Keep using raw isometric PDF uploads. Do not use previews for quantities, design, fabrication or construction.

Tests on DWGs 2 through 6 produced respectively 391, 551, 185, 261 and 130 polygon/polyline paths. The direct DWG reader issued nonzero diagnostics on all five. Standard model-space rendering lost pipe runs. The new preview recovers partial linework, with gaps and omitted objects. Accurate engineering sheets still require validated isometric generation.

From the repository root run python -m scripts.edge_test and python -m scripts.pipeline_test. For the API tests start a separate local test server with no password, cloud access or converter, point ISOFLOW_TEST_SAMPLES at the folder of PDFs, then run python -m scripts.api_test. Use a private test data folder.
