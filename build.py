
import argparse
import json
import os
import re
import shutil
import sys
from pathlib import Path
from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, 'data')
TEMPLATES_DIR = os.path.join(ROOT_DIR, 'templates')
OUTPUT_DIR = os.path.join(ROOT_DIR, 'output')

COMPANY_WORDS_TO_IGNORE = {
    'ag', 'gmbh', 'engineering', 'services', 'service', 'se', 'inc', 'ltd', 'llc', 'co', 'company', 'group',
}


def find_windows_chrome_executable():
    candidates = [
        os.path.expandvars(r'%ProgramFiles%\Google\Chrome\Application\chrome.exe'),
        os.path.expandvars(r'%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe'),
        os.path.expandvars(r'%LocalAppData%\Google\Chrome\Application\chrome.exe'),
    ]
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def find_profile_photo_relpath():
    # Preferred filenames so users can just drop a photo in assets/ without JSON edits.
    candidates = [
        'profile.jpg',
        'profile.jpeg',
        'profile.png',
        'photo.jpg',
        'photo.jpeg',
        'photo.png',
    ]
    for filename in candidates:
        abs_path = os.path.join(ROOT_DIR, 'assets', filename)
        if os.path.exists(abs_path):
            return f'../assets/{filename}'
    return ''


def normalize_company_name(name):
    cleaned = re.sub(r'[^a-z0-9 ]+', ' ', (name or '').lower())
    tokens = [token for token in cleaned.split() if token and token not in COMPANY_WORDS_TO_IGNORE]
    return ' '.join(tokens)


def find_company_logo_relpath(company_key):
    slug = re.sub(r'[^a-z0-9]+', '', (company_key or '').lower())
    if not slug:
        return ''
    filename_candidates = [
        f'{slug}_logo',
        slug,
    ]
    search_dirs = [
        ('assets', 'logos'),
        ('assets',),
    ]
    for base_name in filename_candidates:
        for ext in ('jpg', 'jpeg', 'png', 'webp', 'svg'):
            for path_parts in search_dirs:
                rel_dir = '/'.join(path_parts)
                abs_path = os.path.join(ROOT_DIR, *path_parts, f'{base_name}.{ext}')
                if os.path.exists(abs_path):
                    return f'../{rel_dir}/{base_name}.{ext}'
    return ''


def resolve_company_logo(company_name, company_logo_map):
    exact = company_logo_map.get((company_name or '').lower(), '')
    if exact:
        return exact
    normalized = normalize_company_name(company_name)
    exact_normalized = company_logo_map.get(normalized, '')
    if exact_normalized:
        return exact_normalized
    
    # Fallback: check if any key (e.g. 'porsche') is a word subset of the normalized name
    normalized_words = set(normalized.split())
    for key, logo in company_logo_map.items():
        key_words = set(key.split())
        if key_words and key_words.issubset(normalized_words):
            return logo
            
    return ''


def load_json(path):
    with open(path, 'r', encoding='utf-8') as f:
        return json.load(f)


def render(data, template_name, out_html_path, assets_prefix="../assets"):
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(['html', 'xml'])
    )
    tpl = env.get_template(template_name)
    html = tpl.render(data=data, assets_prefix=assets_prefix)
    os.makedirs(os.path.dirname(out_html_path), exist_ok=True)
    with open(out_html_path, 'w', encoding='utf-8') as f:
        f.write(html)

    css_src = os.path.join(TEMPLATES_DIR, 'style.css')
    css_dst = os.path.join(os.path.dirname(out_html_path), 'style.css')
    if os.path.exists(css_src):
        shutil.copyfile(css_src, css_dst)

    print('Wrote', out_html_path)
    return out_html_path


def try_pdf(html_path, out_pdf_path, engine='auto'):
    if engine in {'auto', 'playwright'}:
        try:
            from playwright.sync_api import sync_playwright
        except Exception:
            if engine == 'playwright':
                print('Playwright is not installed. Install it from requirements.txt or choose another engine.')
                return False
        else:
            try:
                with sync_playwright() as playwright:
                    launch_kwargs = {}
                    if os.name == 'nt':
                        # Fallback to locally installed Chrome if Playwright-managed browser is unavailable.
                        local_chrome = find_windows_chrome_executable()
                        if local_chrome:
                            launch_kwargs['executable_path'] = local_chrome
                    browser = playwright.chromium.launch(**launch_kwargs)
                    page = browser.new_page()
                    page.goto(Path(html_path).resolve().as_uri(), wait_until='networkidle')
                    page.pdf(path=out_pdf_path, format='A4', print_background=True)
                    browser.close()
                print('Wrote', out_pdf_path)
                return True
            except Exception as exc:
                print(f'Playwright PDF generation failed: {exc}')
                if engine == 'playwright':
                    return False

    if engine in {'auto', 'weasyprint'}:
        try:
            from weasyprint import HTML
        except Exception:
            print('WeasyPrint is not installed or its system dependencies are missing.')
            print('HTML was generated successfully. Install requirements from requirements.txt if you want PDF output.')
            return False

        try:
            HTML(html_path).write_pdf(out_pdf_path)
        except Exception as exc:
            print(f'WeasyPrint PDF generation failed: {exc}')
            return False

        print('Wrote', out_pdf_path)
        return True

    return False


def main(lang=None, company=None, theme=None, no_pdf=None, pdf_engine=None, output_name=None, json_file=None):
    os.chdir(ROOT_DIR)

    parser = argparse.ArgumentParser(description='Build resume from JSON data')
    parser.add_argument('--lang', choices=['en', 'de'], default=lang or 'de')
    parser.add_argument('--company', default=company or '')
    parser.add_argument('--theme', choices=['light', 'dark'], default=theme or 'light')
    parser.add_argument('--no-pdf', action='store_true', help='Do not generate PDF')
    parser.add_argument('--pdf-engine', choices=['auto', 'playwright', 'weasyprint'], default=pdf_engine or 'auto')
    args = parser.parse_args()

    # Optional env override lets editor choose a data file without changing this script config.
    env_json_file = os.environ.get('BUILD_JSON_FILE', '').strip()
    effective_json_file = env_json_file or json_file

    # Use explicit JSON file if provided, otherwise fall back to resume_{lang}.json
    if effective_json_file:
        data_file = os.path.join(DATA_DIR, effective_json_file) if not os.path.isabs(effective_json_file) else effective_json_file
    else:
        data_file = os.path.join(DATA_DIR, f'resume_{args.lang}.json')
    if not os.path.exists(data_file):
        print('Data file not found:', data_file)
        sys.exit(1)

    data = load_json(data_file)

    # JSON-level overrides: lang and output_name can be stored inside the data file itself
    if data.get('lang') in ('en', 'de'):
        args.lang = data['lang']
    if data.get('output_name') and not output_name:
        output_name = data['output_name']

    companies = {}
    comp_file = os.path.join(DATA_DIR, 'companies.json')
    if os.path.exists(comp_file):
        companies = load_json(comp_file)

    selected_company = args.company.lower() if args.company else ''
    company_info = companies.get(selected_company, {})
    company_logos = []
    company_logo_map = {}
    for key, info in companies.items():
        # Prefer local file-based logos (e.g. audi_logo.jpg) over static JSON defaults.
        logo = find_company_logo_relpath(key) or info.get('logo', '')
        if not logo:
            continue
        display_name = info.get('name', key)
        company_logos.append({'name': display_name, 'logo': logo})

        raw_keys = [key, display_name]
        for raw_key in raw_keys:
            company_logo_map[raw_key.lower()] = logo
            normalized_key = normalize_company_name(raw_key)
            if normalized_key:
                company_logo_map[normalized_key] = logo

    if isinstance(data.get('experience'), list):
        for exp in data['experience']:
            if isinstance(exp, dict):
                exp['logo'] = resolve_company_logo(exp.get('company', ''), company_logo_map)
    data['meta'] = {
        'lang': args.lang,
        'company': selected_company,
        'company_info': company_info,
        'company_logos': company_logos,
        'company_logo_map': company_logo_map,
        'profile_photo': find_profile_photo_relpath(),
        'theme': args.theme,
    }

    # Use custom output name if provided, otherwise generate default name
    if output_name:
        out_name = output_name
    else:
        out_name = f'resume_{args.lang}'
        if selected_company:
            out_name += f'_{selected_company}'
        out_name += f'_{args.theme}'

    out_html = os.path.join(OUTPUT_DIR, out_name + '.html')
    html_path = render(data, 'modern.html', out_html, assets_prefix='../assets')

    if not args.no_pdf:
        out_pdf = os.path.join(OUTPUT_DIR, out_name + '.pdf')
        try_pdf(html_path, out_pdf, engine=args.pdf_engine)
    
    return out_name


CONFIG_FILE = os.path.join(ROOT_DIR, 'config.json')


def load_config():
    defaults = {
        'json_file': '', 'output_name': '', 'language': 'de',
        'company': '', 'theme': 'light', 'generate_pdf': True, 'pdf_engine': 'auto',
    }
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            defaults.update(json.load(f))
    return defaults


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 1:  # No command-line arguments — use config.json
        cfg = load_config()
        main(lang=cfg['language'], company=cfg['company'], theme=cfg['theme'],
             no_pdf=not cfg['generate_pdf'], pdf_engine=cfg['pdf_engine'],
             output_name=cfg['output_name'], json_file=cfg['json_file'])
    else:
        main()  # Use CLI arguments instead