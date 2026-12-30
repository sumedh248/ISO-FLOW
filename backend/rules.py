"""Reviewed sample observations; these are not project engineering standards."""
RULES = [
    {"id":"extraction-stamp","name":"Extraction stamp","policy":"Remove an isolated EXTRACTED / EXTRACTED ISOMETRIC stamp only when verified by OCR, enclosing rectangle and pixel comparison.","samples":"1–7","automatic":True},
    {"id":"orientation","name":"Orientation","policy":"Flag duplicate north arrows; preserve the verified direction.","samples":"1–3, 8–10","automatic":False},
    {"id":"geometry","name":"Geometry and dimensions","policy":"Preserve pipe connectivity, components, actual measurements and cut lengths. Reposition annotations only with reviewed CAD geometry.","samples":"1–10","automatic":False},
    {"id":"welds","name":"Weld documentation","policy":"Review visible weld identifiers for presentation changes; preserve joint types, records and field weld instructions.","samples":"1–10","automatic":False},
    {"id":"bom","name":"Bills of materials","policy":"Review overflow, item grouping and cross-references. Never change quantities or add components without authoritative data.","samples":"1–10","automatic":False},
    {"id":"references","name":"References and title block","policy":"Review continuation, equipment, area, elevation and installation references; populate missing values only from verified sources.","samples":"4–10","automatic":False},
    {"id":"holds","name":"Hold and compliance notes","policy":"Preserve holds, revision clouds, safety instructions, insulation and material compliance unless an engineer approves a change.","samples":"3–5, 10","automatic":False},
]
