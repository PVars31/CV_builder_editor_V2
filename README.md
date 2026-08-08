# CV Builder

Python tool that builds resume HTML/PDF from JSON and includes a browser editor.

## Quick Start

1. Create and activate a virtual environment (Windows PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install -r requirements.txt
python -m playwright install chromium
```

3. Start visual editor (recommended):

```powershell
python editor.py
```

4. Or build directly:

```powershell
python build.py
```

## Configuration

Use `config.json` for default build settings:

- `json_file`: source JSON inside `data/`
- `output_name`: output filename without extension
- `language`: fallback language (`de`/`en`)
- `company`: optional company slug from `data/companies.json`
- `theme`: `light` or `dark`
- `generate_pdf`: `true` or `false`
- `pdf_engine`: `auto`, `playwright`, or `weasyprint`

Note: `lang` and `output_name` inside each resume JSON can override these defaults.

## Typical Data Files

- `data/web_resume_de.json` (German profile)
- `data/web_resume_en.json` (English profile)

Switch files from the editor dropdown, then click **Build PDF**.

## Required Inputs and Naming Conventions

Use these exact paths/naming rules so the tool picks files automatically.

### Required files

- `build.py`
- `editor.py`
- `config.json`
- `templates/modern.html`
- `templates/style.css`
- At least one resume JSON in `data/` (for example `data/web_resume_de.json`)

### Resume JSON files

Recommended names:

- `data/web_resume_de.json`
- `data/web_resume_en.json`

`config.json` -> `json_file` should point to one of these filenames.

Important JSON fields used by the tool:

- `name`
- `contact` (`location`, `phone`, `email`, `linkedin`, optional `github`)
- `skills` (object of category -> list)
- `experience` (list of entries)
- `education` (list)
- `projects` (list)
- `certifications` (list)
- Optional overrides: `lang`, `output_name`

### Profile photo naming (auto-detected)

Put one file in `assets/` with any of these names:

- `assets/profile.jpg`
- `assets/profile.jpeg`
- `assets/profile.png`
- `assets/photo.jpg`
- `assets/photo.jpeg`
- `assets/photo.png`

If found, it is automatically used in the header.

### Company logos naming

Store logos in `assets/logos/` (or directly in `assets/`).

For each company slug/key (from `data/companies.json`), use either:

- `<slug>_logo.<ext>`
- `<slug>.<ext>`

Supported extensions: `jpg`, `jpeg`, `png`, `webp`, `svg`

Examples:

- `assets/logos/audi_logo.jpg`
- `assets/logos/porsche.svg`

### Output files

Output is written to `output/`:

- HTML: `<output_name>.html`
- PDF: `<output_name>.pdf` (when PDF generation is enabled)

`output_name` comes from:

1. `output_name` inside the selected resume JSON (if present)
2. Otherwise `config.json` -> `output_name`

## Rich Text Bold

Select text in an editable rich-text field and click **Bold**.
The editor stores this as `<mark>...</mark>`, which renders as bold text in the output.
Click **Bold** again on already-bold selected text to remove bold.

## Project Structure

```
build.py
editor.py
config.json
requirements.txt
assets/
data/
templates/
output/
```

## Git-Ready Setup (First Push)

This repo now includes `.gitignore` for:

- `.venv/`
- `__pycache__/`
- generated `output/*.html`, `output/*.pdf`, and `output/style.css`

`output/.gitkeep` is included to keep the `output/` folder tracked.

Initialize and push to a new repository:

```powershell
git init
git add .
git commit -m "Initial commit: CV Builder"
git branch -M main
git remote add origin <YOUR_NEW_REPO_URL>
git push -u origin main
```

## Troubleshooting

- `ModuleNotFoundError`: run `pip install -r requirements.txt`
- PDF not generated: run `python -m playwright install chromium`
- PowerShell activation blocked:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

- WeasyPrint Linux libs (if needed):

```bash
sudo apt install libpango-1.0-0 libpangocairo-1.0-0
```