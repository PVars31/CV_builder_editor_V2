# CV Builder Detailed Repository Guide

This document is a deep technical companion to README.md.
Use this when you need internals, extension guidance, and maintenance context.

## 1. Repository Purpose

This repository provides a resume authoring and generation workflow with two main usage modes:

- Visual editing via a local browser app
- Direct build via Python script

Outputs are generated as HTML, and optionally PDF.

## 2. High-Level Architecture

Core flow:

1. Resume data is authored in JSON files under data/
2. editor.py serves a local single-page editor for modifying that JSON
3. build.py loads selected JSON and renders templates/modern.html with Jinja2
4. templates/style.css is copied into output/style.css
5. PDF export is attempted through Playwright, with WeasyPrint fallback

## 3. Top-Level Files and Directories

- build.py
  - Build orchestrator
  - Loads JSON, enriches metadata, resolves logos/photos, renders HTML, exports PDF

- editor.py
  - Local HTTP server and inlined frontend editor UI/logic
  - Writes JSON and triggers build.py

- config.json
  - Default build/runtime settings
  - Example keys: json_file, output_name, language, company, theme, generate_pdf, pdf_engine

- requirements.txt
  - Python dependencies

- data/
  - Resume JSON input files
  - companies.json for company metadata and logo mapping

- templates/
  - modern.html (Jinja2 template)
  - style.css (render stylesheet copied to output)

- assets/
  - Optional profile photo(s)
  - Optional logos in assets/logos/

- output/
  - Generated HTML/PDF artifacts

## 4. Build System Details

## 4.1 Entrypoint

build.py supports:

- Config-driven mode (no CLI args): values sourced from config.json
- CLI mode: parser arguments control language/company/theme/pdf flags

## 4.2 Data Source Resolution

JSON file selection priority:

1. BUILD_JSON_FILE environment variable (used by editor build endpoint)
2. Function argument json_file
3. Fallback data/resume_<lang>.json

Language/output overrides:

- lang in JSON can override parser language
- output_name in JSON can override config output name

## 4.3 Template Rendering

- Jinja2 renders templates/modern.html with data object
- templates/style.css is copied to output/style.css
- HTML written to output/<name>.html

## 4.4 PDF Export

Engine modes:

- auto: try Playwright first, then WeasyPrint
- playwright: Playwright only
- weasyprint: WeasyPrint only

Windows behavior:

- Attempts Playwright Chromium
- Falls back to locally installed Chrome executable if available

## 5. Editor System Details

editor.py hosts a local HTTP server (127.0.0.1:5050) with API endpoints:

GET:

- / or /index.html: inlined editor UI
- /api/config: active JSON file and available JSON files
- /api/data: selected JSON content

POST:

- /api/select-json: switch active file
- /api/save: write JSON file only
- /api/build: write JSON then run build.py with BUILD_JSON_FILE set

## 5.1 Frontend Editing Behavior

- Rich text areas are contenteditable blocks
- Bold formatting is represented using mark tags
- Bold button toggles mark wrapping on selected text
- Experience achievements are edited as per-bullet rows with add/move/remove controls
- Floating scroll controls allow jump to top and bottom

## 6. Data Contracts

## 6.1 Resume JSON Core Shape

Expected top-level fields commonly include:

- name
- title
- subtitle
- summary
- availability
- visa_status
- contact
- skills
- languages
- additional_info
- interests
- experience
- education
- projects
- certifications

Optional control fields:

- lang
- output_name

## 6.2 contact Object

Common keys:

- location
- phone
- email
- linkedin
- github (optional)
- photo (optional explicit image path)

Template logic auto-normalizes social links by adding https:// if missing.

## 6.3 experience Entries

Typical structure:

- company
- role
- area
- start
- end
- achievements (list)
- Technologies (list)

## 7. Asset and Naming Conventions

## 7.1 Profile Photo Auto-Detection

Supported names under assets/:

- profile.jpg
- profile.jpeg
- profile.png
- photo.jpg
- photo.jpeg
- photo.png

## 7.2 Company Logos

Lookup supports files in:

- assets/logos/
- assets/

Filename patterns by company slug:

- <slug>_logo.<ext>
- <slug>.<ext>

Supported extensions:

- jpg, jpeg, png, webp, svg

## 8. Output Behavior

Generated artifacts:

- output/<output_name>.html
- output/<output_name>.pdf (if enabled)
- output/style.css

## 9. Configuration Reference

config.json keys:

- json_file: default source JSON in data/
- output_name: fallback output filename stem
- language: fallback language when JSON does not override
- company: optional company slug
- theme: light or dark
- generate_pdf: true or false
- pdf_engine: auto, playwright, weasyprint

Notes:

- Keys beginning with underscore are treated as documentation keys and ignored by build config loader
- Per-file JSON overrides can supersede config defaults

## 10. Environment Setup Notes

Windows PowerShell quick setup:

1. python -m venv .venv
2. .venv\Scripts\Activate.ps1
3. pip install -r requirements.txt
4. python -m playwright install chromium

## 11. Git and Publishing Notes

Included repo hygiene:

- .gitignore excludes local envs, cache, generated output artifacts, logs, and env files
- output/.gitkeep preserves folder tracking

First push flow:

1. git init
2. git add .
3. git commit -m "Initial commit"
4. git branch -M main
5. git remote add origin <repo-url>
6. git push -u origin main

## 12. Extension Ideas

Potential future improvements:

- Split frontend code into external static JS/CSS for maintainability
- Add unit tests for helper functions in build pipeline
- Add schema validation for resume JSON before render
- Add import/export tools for external profile formats
- Add multiple visual themes switchable from editor

## 13. Operational Troubleshooting

- Build timeout during /api/build
  - Increase BUILD_TIMEOUT_SEC in editor backend

- PDF fails with Playwright
  - Run playwright install chromium
  - Verify local Chrome fallback path on Windows

- Social links appear non-clickable
  - Ensure URL values are non-empty and use valid host format

- Missing logos
  - Verify slug naming and extension match rules in Section 7

## 14. Maintenance Guidance

When changing behavior, prefer this order:

1. Update template or frontend rendering logic
2. Keep JSON data contract backward compatible
3. Add/adjust README and README_DETAILED notes
4. Run quick sanity checks:
   - python -c "import editor; print('OK')"
   - python -c "import build; print('OK')"

This keeps the repo stable for both daily editing and publication workflows.
