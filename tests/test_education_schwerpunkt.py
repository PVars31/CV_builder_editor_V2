from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape


ROOT = Path(__file__).resolve().parents[1]


def test_education_schwerpunkt_renders():
    data = {
        "name": "Test User",
        "title": "Engineer",
        "subtitle": "",
        "summary": "",
        "contact": {"location": "", "phone": "", "email": "", "linkedin": "", "github": ""},
        "skills": {},
        "experience": [],
        "education": [
            {
                "institution": "Example University",
                "degree": "Master of Engineering",
                "start": "2022",
                "end": "2024",
                "schwerpunkt": ["Embedded Systems", "Robotik", "Regelungstechnik"],
            }
        ],
        "projects": [],
        "certifications": [],
        "languages": [],
        "additional_info": [],
        "interests": [],
        "meta": {"lang": "de", "company_logo_map": {}},
        "lang": "de",
    }

    env = Environment(
        loader=FileSystemLoader(str(ROOT / "templates")),
        autoescape=select_autoescape(["html", "xml"]),
    )
    tpl = env.get_template("modern.html")
    html = tpl.render(data=data, assets_prefix="../assets")

    assert "Schwerpunkt" in html
    assert "Embedded Systems" in html
    assert "Robotik" in html


def test_summary_mark_tags_survive_rendering():
    data = {
        "name": "Test User",
        "title": "Engineer",
        "subtitle": "",
        "summary": "Experienced in <mark>Python</mark> and <mark>validation</mark>.",
        "contact": {"location": "", "phone": "", "email": "", "linkedin": "", "github": ""},
        "skills": {},
        "experience": [],
        "education": [],
        "projects": [],
        "certifications": [],
        "languages": [],
        "additional_info": [],
        "interests": [],
        "meta": {"lang": "de", "company_logo_map": {}},
        "lang": "de",
    }

    env = Environment(
        loader=FileSystemLoader(str(ROOT / "templates")),
        autoescape=select_autoescape(["html", "xml"]),
    )
    tpl = env.get_template("modern.html")
    html = tpl.render(data=data, assets_prefix="../assets")

    assert "<mark>Python</mark>" in html
    assert "<mark>validation</mark>" in html
    assert "&lt;mark&gt;Python&lt;/mark&gt;" not in html
