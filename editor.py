"""
CV Builder - Visual Web Editor
Run this script to open a browser-based form editor for your CV.
No JSON editing required.

Usage:
    python editor.py
"""

import http.server
import json
import os
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from urllib.parse import urlparse

ROOT_DIR = Path(__file__).parent
DATA_DIR = ROOT_DIR / 'data'

# ─── load default JSON file from config.json ───────────────────────────────
def _load_default_json():
  cfg_path = ROOT_DIR / 'config.json'
  if cfg_path.exists():
    import json as _json
    try:
      return _json.loads(cfg_path.read_text(encoding='utf-8')).get('json_file', 'web_resume_de.json')
    except Exception:
      pass
  return 'web_resume_de.json'

DEFAULT_JSON_FILE = _load_default_json()
ACTIVE_JSON_FILE = DEFAULT_JSON_FILE
# ───────────────────────────────────────────────────────────────────────────


def list_json_files():
  return sorted([p.name for p in DATA_DIR.glob('*.json')])


def normalize_json_filename(filename):
  if not filename:
    return ''
  name = os.path.basename(filename.strip())
  if not name.lower().endswith('.json'):
    return ''
  return name


def get_active_json_path():
  return DATA_DIR / ACTIVE_JSON_FILE


PORT = 5050
BUILD_TIMEOUT_SEC = 60


def ensure_active_json_file():
  global ACTIVE_JSON_FILE
  files = list_json_files()
  if ACTIVE_JSON_FILE not in files and files:
    ACTIVE_JSON_FILE = files[0]
  return files


def read_active_json_data():
  json_path = get_active_json_path()
  if json_path.exists():
    return json.loads(json_path.read_text(encoding='utf-8'))
  return {}


def write_active_json_data(payload):
  json_path = get_active_json_path()
  json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')


def select_active_json_file(requested_file):
  global ACTIVE_JSON_FILE
  requested = normalize_json_filename(requested_file)
  available = list_json_files()
  if not requested:
    return False, 'Invalid JSON filename'
  if requested not in available:
    return False, f'File not found in data/: {requested}'
  ACTIVE_JSON_FILE = requested
  return True, ''


def run_build_for_active_json():
  build_env = os.environ.copy()
  build_env['BUILD_JSON_FILE'] = ACTIVE_JSON_FILE
  return subprocess.run(
    [sys.executable, str(ROOT_DIR / 'build.py')],
    cwd=str(ROOT_DIR),
    capture_output=True,
    text=True,
    env=build_env,
    timeout=BUILD_TIMEOUT_SEC,
  )

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>CV Editor</title>
<style>
  :root{
    --bg-top:#f5f9ff;
    --bg-bottom:#e6eefb;
    --ink:#142033;
    --muted:#60728d;
    --primary:#1b57ac;
    --primary-strong:#113f86;
    --primary-soft:#eaf2ff;
    --accent:#1ca5c9;
    --accent-soft:#e9fbff;
    --card:#ffffff;
    --card-border:#d2def2;
    --field:#fcfdff;
    --field-border:#c8d6ea;
    --danger:#d53f3f;
    --font-ui:"Segoe UI Variable","Aptos","Trebuchet MS","Segoe UI",sans-serif;
    --font-editor:"Calibri","Segoe UI","Tahoma","Verdana",sans-serif;
  }
  *{box-sizing:border-box;margin:0;padding:0}
  body{font-family:var(--font-ui);background:
    radial-gradient(1100px 520px at -10% -8%, rgba(28,165,201,.14) 0%, transparent 58%),
    radial-gradient(900px 420px at 110% 8%, rgba(27,87,172,.15) 0%, transparent 56%),
    linear-gradient(180deg,var(--bg-top) 0%,var(--bg-bottom) 100%);
    color:var(--ink)}
  header{background:linear-gradient(125deg,#0f3f86 0%,#1b57ac 46%,#248ec4 100%);color:#fff;padding:15px 30px;display:flex;align-items:center;justify-content:space-between;position:sticky;top:0;z-index:100;box-shadow:0 12px 28px rgba(11,43,92,.34)}
  header h1{font-size:19px;font-weight:760;letter-spacing:.38px}
  .header-actions{display:flex;gap:10px;align-items:center}
  .file-switch{display:flex;gap:8px;align-items:center;background:rgba(255,255,255,.19);backdrop-filter:blur(7px);padding:6px 10px;border:1px solid rgba(255,255,255,.3);border-radius:11px}
  .file-switch label{font-size:12px;font-weight:700;letter-spacing:.34px;text-transform:uppercase;color:#f4f8ff}
  .file-switch select{height:34px;min-width:220px;border:1px solid rgba(255,255,255,.5);border-radius:8px;background:#fff;color:var(--ink);padding:0 8px;font-size:13px;box-shadow:inset 0 1px 2px rgba(12,32,68,.06)}
  .btn{padding:8px 20px;border:none;border-radius:8px;font-size:14px;font-weight:650;cursor:pointer;transition:all .15s}
  .btn-primary{background:linear-gradient(180deg,#ffffff 0%,#e8f2ff 100%);color:var(--primary-strong);border:1px solid #bad0ef;box-shadow:0 4px 12px rgba(13,57,120,.16)}
  .btn-primary:hover{background:linear-gradient(180deg,#ffffff 0%,#dcecff 100%);transform:translateY(-1px)}
  .btn-danger{background:linear-gradient(180deg,#f66565 0%,var(--danger) 100%);color:#fff}
  .btn-danger:hover{background:linear-gradient(180deg,#ec5d5d 0%,#bf3333 100%)}
  .btn-sm{padding:5px 12px;font-size:13px;background:linear-gradient(180deg,var(--primary) 0%,var(--primary-strong) 100%);color:#fff;border:none;border-radius:6px;cursor:pointer;box-shadow:0 4px 10px rgba(19,63,134,.2)}
  .btn-sm:hover{filter:brightness(1.04)}
  .btn-sm.remove{background:linear-gradient(180deg,#ea5a5a 0%,#c93535 100%)}
  .btn-sm.remove:hover{filter:brightness(1.04)}
  main{max-width:980px;margin:30px auto;padding:0 20px 64px}
  .card{background:rgba(255,255,255,.9);backdrop-filter:blur(6px);border:1px solid var(--card-border);border-radius:14px;box-shadow:0 14px 34px rgba(17,55,112,.12);margin-bottom:22px;overflow:hidden;position:relative;transition:transform .18s ease, box-shadow .18s ease}
  .card::before{content:"";position:absolute;left:0;top:0;bottom:0;width:4px;background:linear-gradient(180deg,var(--primary) 0%,var(--accent) 100%)}
  .card:hover{transform:translateY(-1px);box-shadow:0 16px 36px rgba(17,55,112,.16)}
  .card-header{background:linear-gradient(180deg,#f9fcff 0%,#f1f7ff 100%);border-bottom:1px solid var(--card-border);padding:13px 20px 13px 22px;font-size:14px;font-weight:750;color:var(--primary);cursor:pointer;display:flex;justify-content:space-between;user-select:none}
  .card-header:hover{background:linear-gradient(180deg,#f3f8ff 0%,#eaf3ff 100%)}
  .card-body{padding:20px}
  .field{margin-bottom:16px}
  .field label{display:block;font-size:12px;font-weight:680;color:var(--muted);margin-bottom:5px;text-transform:uppercase;letter-spacing:.45px}
  .field input,.field textarea,.field select{width:100%;padding:8px 11px;border:1px solid var(--field-border);border-radius:8px;font-size:15px;font-family:var(--font-editor);font-weight:500;line-height:1.45;letter-spacing:.01em;resize:vertical;background:var(--field);box-shadow:inset 0 1px 2px rgba(16,49,100,.06)}
  .field input:focus,.field textarea:focus{outline:none;border-color:var(--primary);box-shadow:0 0 0 3px rgba(31,95,183,.15), inset 0 1px 2px rgba(16,49,100,.04)}
  .field textarea{min-height:70px}
  .field small{display:block;margin-top:4px;color:#718096;font-size:12px}
  .row{display:grid;grid-template-columns:1fr 1fr;gap:14px}
  .row3{display:grid;grid-template-columns:1fr 1fr 1fr;gap:14px}
  .entry{border:1px solid #dbe5f3;border-radius:10px;padding:16px;margin-bottom:14px;background:linear-gradient(180deg,#fdfeff 0%,#f3f8ff 100%);position:relative;box-shadow:0 4px 12px rgba(34,79,150,.06)}
  .entry-header{display:flex;justify-content:space-between;align-items:center;margin-bottom:12px}
  .entry-title{font-weight:700;font-size:14px;color:#2a3b52}
  .add-entry{margin-top:4px}
  #toast{position:fixed;bottom:28px;right:28px;background:linear-gradient(180deg,#2f8a57 0%,#276749 100%);color:#fff;padding:12px 22px;border-radius:9px;font-size:14px;display:none;z-index:999;box-shadow:0 8px 18px rgba(14,52,35,.28)}
  #toast.error{background:linear-gradient(180deg,#d94d4d 0%,#b93636 100%)}
  .highlight-tip{font-size:12px;color:#6a5722;background:#fff8dc;border:1px solid #e8cd70;border-radius:6px;padding:5px 9px;margin-top:4px;display:inline-block}
  .collapsed .card-body{display:none}
  .field-toolbar{display:flex;gap:4px;margin-bottom:4px}
  .fmt-btn{padding:2px 10px;border:1px solid #c8d6ea;border-radius:6px;background:linear-gradient(180deg,#fbfdff 0%,#eef5ff 100%);cursor:pointer;font-size:13px;font-weight:800;color:var(--primary);line-height:1.6;box-shadow:0 2px 7px rgba(23,73,146,.08)}
  .fmt-btn:hover{background:linear-gradient(180deg,#f5f9ff 0%,#e5efff 100%);border-color:var(--primary)}
  .fmt-bold{min-width:190px;padding:5px 16px;font-size:13px;line-height:1.25;border-color:#d8aa22;background:linear-gradient(180deg,#fff7c9 0%,#ffd96b 100%);color:#4e3300;box-shadow:0 3px 10px rgba(194,143,0,.3)}
  .fmt-bold:hover{background:linear-gradient(180deg,#fff2ad 0%,#ffcf49 100%);border-color:#b88400;color:#3f2900}
  .field-wrap{position:relative;display:block}
  .rich-field{width:100%;padding:8px 11px;border:1px solid var(--field-border);border-radius:8px;font-size:15px;font-family:var(--font-editor);font-weight:500;min-height:70px;background:var(--field);line-height:1.55;letter-spacing:.01em;white-space:pre-wrap;word-break:break-word;outline:none;cursor:text;color:var(--ink);box-shadow:inset 0 1px 2px rgba(16,49,100,.06)}
  .rich-field:focus{border-color:var(--primary);box-shadow:0 0 0 3px rgba(31,95,183,.14)}
  .rich-field mark{background:transparent;font-weight:700;color:#000}
  .ach-list{display:grid;gap:6px}
  .ach-item{border:1px solid #d7e3f4;border-radius:7px;padding:5px 6px;background:#fff}
  .ach-head{display:flex;justify-content:space-between;align-items:center;margin-bottom:3px}
  .ach-label{font-size:11px;font-weight:700;color:#2d5da8}
  .ach-actions{display:flex;gap:3px}
  .ach-btn{padding:1px 6px;border:1px solid #cbd5e0;border-radius:4px;background:#f7faff;cursor:pointer;font-size:11px;font-weight:700;color:#2d5da8;line-height:1.2}
  .ach-actions .fmt-btn{padding:1px 6px;font-size:11px;line-height:1.2}
  .ach-actions .fmt-bold{width:clamp(300px,50vw,620px);padding:3px 14px;font-size:12px}
  .ach-btn:hover{background:#eef3ff;border-color:#2d5da8}
  .ach-btn.remove{color:#c53030;border-color:#f1b6b6;background:#fff5f5}
  .ach-btn.remove:hover{background:#ffeaea;border-color:#e98d8d}
  .scroll-fab{position:fixed;right:22px;bottom:26px;display:grid;gap:8px;z-index:980}
  .scroll-fab button{width:40px;height:40px;border:1px solid #aac2e8;border-radius:999px;background:linear-gradient(180deg,#ffffff 0%,#e7f2ff 100%);color:var(--primary);font-size:18px;font-weight:800;line-height:1;cursor:pointer;box-shadow:0 8px 18px rgba(27,87,172,.24)}
  .scroll-fab button:hover{background:linear-gradient(180deg,#f8fbff 0%,#e6f0ff 100%);border-color:var(--primary)}
  .scroll-fab button[hidden]{display:none}
  .skill-entry{padding:7px 8px;margin-bottom:6px;border-radius:7px}
  .skill-entry .entry-header{margin-bottom:4px}
  .skill-entry .entry-title{font-size:11px}
  .skill-entry .btn-sm{padding:2px 7px;font-size:11px}
  .skill-row{grid-template-columns:minmax(130px,.6fr) minmax(0,1.65fr);gap:8px}
  .skill-entry .field{margin-bottom:6px}
  .skill-entry .field label{font-size:10px;margin-bottom:3px}
  .project-entry{padding:10px 11px;margin-bottom:8px;border-radius:7px}
  .project-entry .entry-header{margin-bottom:6px}
  .project-entry .entry-title{font-size:12px}
  .project-entry .btn-sm{padding:3px 9px;font-size:12px}
  .project-entry .field{margin-bottom:8px}
  .project-entry .field label{font-size:11px;margin-bottom:4px}
  .project-entry .field-toolbar{margin-bottom:3px}
</style>
</head>
<body>
<header>
  <h1>CV Editor</h1>
  <div class="header-actions">
    <div class="file-switch">
      <label for="json-file-select">JSON</label>
      <select id="json-file-select" onchange="switchJsonFile()"></select>
    </div>
    <button type="button" class="btn btn-primary" onclick="saveOnly()">💾 Save JSON</button>
    <button type="button" class="btn btn-primary" onclick="buildPDF()">⚡ Build PDF</button>
  </div>
</header>

<main id="app">Loading...</main>
<div id="toast"></div>
<div class="scroll-fab" aria-label="Page scroll controls">
  <button type="button" id="scroll-up" onclick="scrollToTop()" title="Scroll to top" aria-label="Scroll to top">↑</button>
  <button type="button" id="scroll-down" onclick="scrollToBottom()" title="Scroll to bottom" aria-label="Scroll to bottom">↓</button>
</div>

<script>
let data = {};
let currentJsonFile = '';

async function loadConfig(){
  const r = await fetch('/api/config');
  const cfg = await r.json();
  currentJsonFile = cfg.active_json_file || '';
  const select = document.getElementById('json-file-select');
  const options = (cfg.files || []).map((f)=>`<option value="${esc(f)}">${esc(f)}</option>`).join('');
  select.innerHTML = options;
  select.value = currentJsonFile;
}

async function loadData(){
  await loadConfig();
  const r = await fetch('/api/data');
  data = await r.json();
  normalizeData();
  render();
}

async function switchJsonFile(){
  const select = document.getElementById('json-file-select');
  const file = select.value;
  const r = await fetch('/api/select-json', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({file: file})
  });
  const res = await r.json();
  if(!res.ok){
    toast('Switch failed: ' + (res.error || 'Unknown error'), true);
    select.value = currentJsonFile;
    return;
  }
  currentJsonFile = res.active_json_file;
  await loadData();
  toast('Switched to ' + currentJsonFile);
}

function normalizeData(){
  if(!data || typeof data !== 'object') data = {};
  if(!data.contact || typeof data.contact !== 'object') data.contact = {};
  if(!data.skills || typeof data.skills !== 'object' || Array.isArray(data.skills)) data.skills = {};

  ['languages','additional_info','interests','experience','education','projects','certifications'].forEach((k)=>{
    if(!Array.isArray(data[k])) data[k] = [];
  });

  (data.education || []).forEach((edu)=>{
    if(!edu || typeof edu !== 'object') return;
    if(typeof edu.schwerpunkt === 'string'){
      edu.schwerpunkt = edu.schwerpunkt.split(',').map(s=>s.trim()).filter(Boolean);
    }
    if(!Array.isArray(edu.schwerpunkt)) edu.schwerpunkt = [];
  });

  ['location','phone','email','linkedin'].forEach((k)=>{
    if(typeof data.contact[k] !== 'string') data.contact[k] = '';
  });
}

function val(path, fallback=''){
  return path.split('.').reduce((o,k)=>o&&o[k]!=null?o[k]:fallback, data);
}

function set(path, value){
  const keys = path.split('.');
  let obj = data;
  for(let i=0;i<keys.length-1;i++){
    if(!obj[keys[i]]) obj[keys[i]]={};
    obj = obj[keys[i]];
  }
  obj[keys[keys.length-1]] = value;
}

function card(title, id, content, collapsed=false){
  return `<div class="card ${collapsed?'collapsed':''}" id="card-${id}">
    <div class="card-header" onclick="toggleCard('${id}')">${title}<span>▾</span></div>
    <div class="card-body">${content}</div>
  </div>`;
}

function toggleCard(id){
  document.getElementById('card-'+id).classList.toggle('collapsed');
}

function field(label, id, value='', type='input', hint='', cb=''){
  if(type === 'textarea'){
    const handler = cb || `syncRich('${id}')`;
    const toolbar = `<div class="field-toolbar"><button type="button" class="fmt-btn fmt-bold" onclick="toggleBold('${id}')" title="Toggle bold for selected text">Bold</button></div>`;
    const tag = `<div id="${id}" class="rich-field" contenteditable="true" oninput="${handler}" onpaste="pastePlain(event)">${richHtml(value)}</div>`;
    return `<div class="field"><label>${label}</label>${toolbar}${tag}${hint?`<small>${hint}</small>`:''}</div>`;
  }
  const handler = cb || `sync('${id}')`;
  return `<div class="field"><label>${label}</label><input id="${id}" value="${esc(value)}" oninput="${handler}">${hint?`<small>${hint}</small>`:''}</div>`;
}

function esc(s){ return String(s||'').replace(/&/g,'&amp;').replace(/"/g,'&quot;').replace(/</g,'&lt;'); }

function findMarkAncestor(node, root){
  let n = node;
  while(n && n !== root){
    if(n.nodeType === 1 && n.tagName && n.tagName.toLowerCase() === 'mark') return n;
    n = n.parentNode;
  }
  return null;
}

function unwrapMarksInFragment(fragment){
  const walker = document.createTreeWalker(fragment, NodeFilter.SHOW_ELEMENT, null);
  const marks = [];
  let n;
  while((n = walker.nextNode())){
    if(n.tagName && n.tagName.toLowerCase() === 'mark') marks.push(n);
  }
  marks.forEach(mark=>{
    const parent = mark.parentNode;
    while(mark.firstChild) parent.insertBefore(mark.firstChild, mark);
    parent.removeChild(mark);
  });
}

function splitMarkAndUnboldRange(markEl, range){
  const text = markEl.textContent || '';

  const startMeasure = range.cloneRange();
  startMeasure.selectNodeContents(markEl);
  startMeasure.setEnd(range.startContainer, range.startOffset);
  const start = startMeasure.toString().length;

  const endMeasure = range.cloneRange();
  endMeasure.selectNodeContents(markEl);
  endMeasure.setEnd(range.endContainer, range.endOffset);
  const end = endMeasure.toString().length;

  const before = text.slice(0, start);
  const middle = text.slice(start, end);
  const after = text.slice(end);

  const frag = document.createDocumentFragment();
  let middleNode = null;

  if(before){
    const beforeMark = document.createElement('mark');
    beforeMark.textContent = before;
    frag.appendChild(beforeMark);
  }
  if(middle){
    middleNode = document.createTextNode(middle);
    frag.appendChild(middleNode);
  }
  if(after){
    const afterMark = document.createElement('mark');
    afterMark.textContent = after;
    frag.appendChild(afterMark);
  }

  markEl.parentNode.replaceChild(frag, markEl);

  if(middleNode){
    const sel = window.getSelection();
    const newRange = document.createRange();
    newRange.setStart(middleNode, middleNode.textContent.length);
    newRange.collapse(true);
    sel.removeAllRanges();
    sel.addRange(newRange);
  }
}

function toggleBold(id){
  const el = document.getElementById(id);
  if(!el) return;
  const sel = window.getSelection();
  if(!sel || sel.rangeCount===0 || sel.isCollapsed) return;
  const range = sel.getRangeAt(0);
  if(!el.contains(range.commonAncestorContainer)) return;

  const startMark = findMarkAncestor(range.startContainer, el);
  const endMark = findMarkAncestor(range.endContainer, el);
  if(startMark && startMark === endMark){
    splitMarkAndUnboldRange(startMark, range);
    el.dispatchEvent(new Event('input',{bubbles:true}));
    return;
  }

  const frag = range.extractContents();
  const hasMark = frag.querySelector && frag.querySelector('mark');
  if(hasMark){
    unwrapMarksInFragment(frag);
    range.insertNode(frag);
    range.collapse(false);
    sel.removeAllRanges();
    sel.addRange(range);
    el.dispatchEvent(new Event('input',{bubbles:true}));
    return;
  }

  const mark = document.createElement('mark');
  mark.appendChild(frag);
  range.insertNode(mark);
  range.setStartAfter(mark);
  range.collapse(true);
  sel.removeAllRanges();
  sel.addRange(range);
  el.dispatchEvent(new Event('input',{bubbles:true}));
}

// Convert raw text with <mark> tags to HTML for contenteditable
function richHtml(text){
  const s=String(text||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  return s.replace(/&lt;mark&gt;([\s\S]*?)&lt;\/mark&gt;/g,'<mark>$1</mark>').replace(/\n/g,'<br>');
}

// Serialize contenteditable HTML back to raw text, preserving <mark> tags
function rawText(el){
  function walk(n){
    if(n.nodeType===3) return n.textContent;
    if(n.nodeType!==1) return '';
    const t=n.tagName.toLowerCase();
    if(t==='br') return '\n';
    const inner=Array.from(n.childNodes).map(walk).join('');
    if(t==='mark') return '<mark>'+inner+'</mark>';
    if(t==='div') return '\n'+inner;
    return inner;
  }
  return Array.from(el.childNodes).map(walk).join('').replace(/^\n/,'');
}

function getVal(id){
  const el=document.getElementById(id);
  if(!el) return '';
  return el.getAttribute('contenteditable')==='true' ? rawText(el) : (el.value||'');
}

function syncRich(id){ set(id.replace(/__/g,'.'), getVal(id)); }

function pastePlain(e){
  e.preventDefault();
  const text=(e.clipboardData||window.clipboardData).getData('text/plain');
  if(document.execCommand) document.execCommand('insertText',false,text);
  else{
    const sel=window.getSelection();
    if(!sel||!sel.rangeCount) return;
    const r=sel.getRangeAt(0);
    r.deleteContents();
    r.insertNode(document.createTextNode(text));
    r.collapse(false);
    sel.removeAllRanges();
    sel.addRange(r);
  }
}

function sync(id){
  const el = document.getElementById(id);
  if(!el) return;
  set(id.replace(/__/g,'.'), el.value);
}

function render(){
  const app = document.getElementById('app');
  app.innerHTML = [
    renderBasic(),
    renderContact(),
    renderSkills(),
    renderExperience(),
    renderEducation(),
    renderProjects(),
    renderCertifications(),
    renderLanguages(),
    renderExtras(),
  ].join('');
}

function renderBasic(){
  return card('👤 Basic Info','basic',`
    ${field('Full Name','name',val('name'))}
    ${field('Job Title','title',val('title'))}
    ${field('Subtitle (tag line)','subtitle',val('subtitle'))}
    ${field('Summary / Profile','summary',val('summary'),'textarea','Paste your full summary here. Use <mark>text</mark> for bold black emphasis.')}
    <div class="row">
      ${field('Availability','availability',val('availability'))}
      ${field('Visa / Work Status','visa_status',val('visa_status'))}
    </div>
    <div class="highlight-tip">💡 Tip: wrap text with &lt;mark&gt;important&lt;/mark&gt; for bold black emphasis in the PDF</div>
  `);
}

function renderContact(){
  return card('📬 Contact','contact',`
    <div class="row">
      ${field('Location','contact.location',val('contact.location'))}
      ${field('Phone','contact.phone',val('contact.phone'))}
    </div>
    <div class="row">
      ${field('Email','contact.email',val('contact.email'))}
      ${field('LinkedIn URL','contact.linkedin',val('contact.linkedin'),'input','e.g. linkedin.com/in/yourname')}
    </div>
    ${field('GitHub URL (optional)','contact.github',val('contact.github'),'input','e.g. github.com/yourname')}
  `);
}

function renderSkills(){
  const skills = val('skills', {});
  const entries = Object.entries(skills).map(([cat, items], i)=>`
    <div class="entry skill-entry" id="skill-entry-${i}">
      <div class="entry-header">
        <span class="entry-title">Category ${i+1}</span>
        <div class="ach-actions">
          <button class="ach-btn" onclick="moveSkillCat(${i}, -1)" title="Move category up">↑</button>
          <button class="ach-btn" onclick="moveSkillCat(${i}, 1)" title="Move category down">↓</button>
          <button class="btn-sm remove" onclick="removeSkillCat(${i})">Remove</button>
        </div>
      </div>
      <div class="row skill-row">
        <div class="field"><label>Category Name</label><input id="skill-cat-${i}" value="${esc(cat)}" oninput="updateSkillCat(${i})"></div>
        <div class="field"><label>Skills (comma-separated)</label><input id="skill-items-${i}" value="${esc(items.join(', '))}" oninput="updateSkillItems(${i})"></div>
      </div>
    </div>`).join('');
  return card('🛠 Skills','skills',`
    <div id="skill-list">${entries}</div>
    <button type="button" class="btn-sm add-entry" onclick="addSkillCat()">+ Add Category</button>
  `);
}

function getSkillCats(){
  const list = {};
  const entries = document.querySelectorAll('.skill-entry');
  entries.forEach((entry) => {
    const catInput = entry.querySelector('input[id^="skill-cat-"]');
    const itemInput = entry.querySelector('input[id^="skill-items-"]');
    const cat = catInput?.value?.trim() || '';
    const items = (itemInput?.value || '').split(',').map(s => s.trim()).filter(Boolean);
    if(cat) list[cat] = items;
  });
  return list;
}

function ensureSkillOrder(){
  const ordered = Object.entries(data.skills || {});
  data.skills = Object.fromEntries(ordered.filter(([cat]) => cat && cat.trim()));
}

function updateSkillCat(){
  data.skills = getSkillCats();
}
function updateSkillItems(){
  data.skills = getSkillCats();
}
function moveSkillCat(index, step){
  const entries = Object.entries(data.skills || {});
  const next = index + step;
  if(next < 0 || next >= entries.length) return;
  [entries[index], entries[next]] = [entries[next], entries[index]];
  data.skills = Object.fromEntries(entries);
  render();
}
function removeSkillCat(i){
  const entries = Object.entries(data.skills || {});
  if(i >= 0 && i < entries.length) entries.splice(i, 1);
  data.skills = Object.fromEntries(entries);
  render();
}
function addSkillCat(){
  const current = Object.entries(data.skills || {});
  current.push(['', []]);
  data.skills = Object.fromEntries(current);
  render();
}

function renderExperience(){
  const exps = val('experience',[]);
  const entries = exps.map((exp,i)=>`
    <div class="entry">
      <div class="entry-header">
        <span class="entry-title">${esc(exp.company||'New Entry')}</span>
        <button class="btn-sm remove" onclick="removeExp(${i})">Remove</button>
      </div>
      <div class="row">
        ${field('Company','exp-company-'+i,exp.company||'')}
        ${field('Role / Title','exp-role-'+i,exp.role||'')}
      </div>
      <div class="row3">
        ${field('Area / Team','exp-area-'+i,exp.area||'')}
        ${field('Start','exp-start-'+i,exp.start||'')}
        ${field('End','exp-end-'+i,exp.end||'')}
      </div>
      <div class="field">
        <label>Achievements</label>
        <div class="ach-list">
          ${renderExpAchievementRows(exp, i)}
        </div>
        <button type="button" class="btn-sm add-entry" onclick="addExpAchievement(${i})">+ Add Bullet</button>
        <small>Each row is one bullet point. Use B for bold text and Enter to add the next bullet.</small>
      </div>
      <div class="field">
        <label>Technologies (comma-separated)</label>
        <input id="exp-tech-${i}" value="${esc((exp.Technologies||[]).join(', '))}" oninput="updateExp(${i})">
      </div>
    </div>`).join('');
  return card('💼 Experience','experience',`
    <div id="exp-list">${entries}</div>
    <button type="button" class="btn-sm add-entry" onclick="addExp()">+ Add Experience</button>
  `);
}

function renderExpAchievementRows(exp, i){
  const list = Array.isArray(exp.achievements) && exp.achievements.length ? exp.achievements : [''];
  return list.map((ach, j)=>`
    <div class="ach-item">
      <div class="ach-head">
        <div class="ach-label">Bullet ${j+1}</div>
        <div class="ach-actions">
          <button type="button" class="fmt-btn fmt-bold" onclick="toggleBold('exp-ach-${i}-${j}')" title="Toggle bold for selected text">Bold</button>
          <button type="button" class="ach-btn" onclick="moveExpAchievement(${i}, ${j}, -1)" title="Move up">↑</button>
          <button type="button" class="ach-btn" onclick="moveExpAchievement(${i}, ${j}, 1)" title="Move down">↓</button>
          <button type="button" class="ach-btn remove" onclick="removeExpAchievement(${i}, ${j})" title="Remove bullet">✕</button>
        </div>
      </div>
      <div id="exp-ach-${i}-${j}" class="rich-field" contenteditable="true" oninput="updateExpAchievement(${i}, ${j})" onkeydown="handleExpAchievementKeydown(event, ${i}, ${j})" onpaste="pastePlain(event)">${richHtml(ach||'')}</div>
    </div>
  `).join('');
}

function focusRichField(id){
  setTimeout(()=>{
    const el = document.getElementById(id);
    if(!el) return;
    el.focus();
    const range = document.createRange();
    range.selectNodeContents(el);
    range.collapse(true);
    const sel = window.getSelection();
    if(!sel) return;
    sel.removeAllRanges();
    sel.addRange(range);
  }, 40);
}

function ensureExperienceCardOpen(){
  setTimeout(()=>document.getElementById('card-experience')?.classList.remove('collapsed'),50);
}

function updateExpAchievement(i, j){
  if(!Array.isArray(data.experience) || !data.experience[i]) return;
  if(!Array.isArray(data.experience[i].achievements)) data.experience[i].achievements = [];
  data.experience[i].achievements[j] = getVal(`exp-ach-${i}-${j}`);
}

function handleExpAchievementKeydown(e, i, j){
  if(e.key === 'Enter' && !e.shiftKey){
    e.preventDefault();
    addExpAchievement(i, j);
  }
}

function addExpAchievement(i, afterIndex){
  if(!Array.isArray(data.experience) || !data.experience[i]) return;
  updateExp(i);
  if(!Array.isArray(data.experience[i].achievements)) data.experience[i].achievements = [];
  const insertAt = Number.isInteger(afterIndex) ? afterIndex + 1 : data.experience[i].achievements.length;
  data.experience[i].achievements.splice(insertAt, 0, '');
  render();
  ensureExperienceCardOpen();
  focusRichField(`exp-ach-${i}-${insertAt}`);
}

function removeExpAchievement(i, j){
  if(!Array.isArray(data.experience) || !data.experience[i]) return;
  updateExp(i);
  const list = data.experience[i].achievements || [];
  list.splice(j, 1);
  if(!list.length) list.push('');
  data.experience[i].achievements = list;
  const nextIndex = Math.max(0, j - 1);
  render();
  ensureExperienceCardOpen();
  focusRichField(`exp-ach-${i}-${nextIndex}`);
}

function moveExpAchievement(i, j, step){
  if(!Array.isArray(data.experience) || !data.experience[i]) return;
  updateExp(i);
  const list = data.experience[i].achievements || [];
  const next = j + step;
  if(next < 0 || next >= list.length) return;
  [list[j], list[next]] = [list[next], list[j]];
  data.experience[i].achievements = list;
  render();
  ensureExperienceCardOpen();
  focusRichField(`exp-ach-${i}-${next}`);
}

function updateExp(i){
  if(!Array.isArray(data.experience) || !data.experience[i]) return;
  const e = data.experience[i];
  e.company = document.getElementById(`exp-company-${i}`)?.value||'';
  e.role    = document.getElementById(`exp-role-${i}`)?.value||'';
  e.area    = document.getElementById(`exp-area-${i}`)?.value||'';
  e.start   = document.getElementById(`exp-start-${i}`)?.value||'';
  e.end     = document.getElementById(`exp-end-${i}`)?.value||'';
  e.achievements = Array.from(document.querySelectorAll(`[id^="exp-ach-${i}-"]`)).map(el=>getVal(el.id).trim()).filter(Boolean);
  e.Technologies = (document.getElementById(`exp-tech-${i}`)?.value||'').split(',').map(s=>s.trim()).filter(Boolean);
}

function updateProject(i){
  if(!Array.isArray(data.projects) || !data.projects[i]) return;
  data.projects[i].title       = document.getElementById(`proj-title-${i}`)?.value||'';
  data.projects[i].description = getVal(`proj-desc-${i}`);
}

function removeExp(i){
  if(!Array.isArray(data.experience)) return;
  data.experience.splice(i,1);
  render();
}
function addExp(){
  if(!Array.isArray(data.experience)) data.experience = [];
  data.experience.push({company:'',role:'',area:'',start:'',end:'',achievements:[],Technologies:[]});
  render();
  setTimeout(()=>document.getElementById('card-experience').classList.remove('collapsed'),50);
}

function renderEducation(){
  const edu = val('education',[]);
  const entries = edu.map((e,i)=>`
    <div class="entry">
      <div class="entry-header">
        <span class="entry-title">${esc(e.institution||'New Entry')}</span>
        <button class="btn-sm remove" onclick="removeEdu(${i})">Remove</button>
      </div>
      <div class="row">
        ${field('Institution','edu-inst-'+i,e.institution||'')}
        ${field('Degree / Program','edu-deg-'+i,e.degree||'')}
      </div>
      <div class="row">
        ${field('Start','edu-start-'+i,e.start||'')}
        ${field('End','edu-end-'+i,e.end||'')}
      </div>
      ${field('Schwerpunkt / Relevant Subjects','edu-schwerpunkt-'+i, Array.isArray(e.schwerpunkt)?e.schwerpunkt.join(', '):(e.schwerpunkt||''), 'input', 'e.g. Regelungstechnik, Robotik, Embedded Systems')}
    </div>`).join('');
  return card('🎓 Education','education',`
    <div id="edu-list">${entries}</div>
    <button type="button" class="btn-sm add-entry" onclick="addEdu()">+ Add Education</button>
  `, true);
}

function updateEdu(i){
  const e = data.education[i];
  e.institution = document.getElementById(`edu-inst-${i}`)?.value||'';
  e.degree      = document.getElementById(`edu-deg-${i}`)?.value||'';
  e.start       = document.getElementById(`edu-start-${i}`)?.value||'';
  e.end         = document.getElementById(`edu-end-${i}`)?.value||'';
  e.schwerpunkt = (document.getElementById(`edu-schwerpunkt-${i}`)?.value||'')
    .split(',')
    .map(s => s.trim())
    .filter(Boolean);
}

['inst','deg','start','end','schwerpunkt'].forEach(k=>{
  // wire up via oninput in the field already; just need the remove/add handlers
});

function removeEdu(i){ data.education.splice(i,1); render(); }
function addEdu(){
  if(!data.education) data.education=[];
  data.education.push({institution:'',degree:'',start:'',end:'',schwerpunkt:[]});
  render();
  setTimeout(()=>document.getElementById('card-education').classList.remove('collapsed'),50);
}

function renderProjects(){
  const projects = val('projects',[]);
  const entries = projects.map((p,i)=>`
    <div class="entry project-entry">
      <div class="entry-header">
        <span class="entry-title">${esc(p.title||'New Project')}</span>
        <button class="btn-sm remove" onclick="removeProject(${i})">Remove</button>
      </div>
      ${field('Title','proj-title-'+i,p.title||'','input','',`updateProject(${i})`)}
      ${field('Description','proj-desc-'+i,p.description||'','textarea','',`updateProject(${i})`)}
    </div>`).join('');
  return card('📁 Projects','projects',`
    <div id="proj-list">${entries}</div>
    <button type="button" class="btn-sm add-entry" onclick="addProject()">+ Add Project</button>
  `, true);
}

function removeProject(i){ (data.projects||[]).forEach((_,j)=>updateProject(j)); data.projects.splice(i,1); render(); }
function addProject(){
  if(!data.projects) data.projects=[];
  (data.projects).forEach((_,j)=>updateProject(j));
  data.projects.push({title:'',description:''});
  render();
  setTimeout(()=>document.getElementById('card-projects').classList.remove('collapsed'),50);
}

function renderCertifications(){
  const certs = val('certifications',[]);
  const entries = certs.map((c,i)=>`
    <div class="entry">
      <div class="entry-header">
        <span class="entry-title">${esc(c.title||c.name||'New Cert')}</span>
        <button class="btn-sm remove" onclick="removeCert(${i})">Remove</button>
      </div>
      <div class="row">
        ${field('Title','cert-title-'+i,c.title||c.name||'')}
        ${field('Issuer','cert-issuer-'+i,c.issuer||'')}
      </div>
      <div class="row">
        ${field('Date','cert-date-'+i,c.date||'')}
        ${field('Description','cert-desc-'+i,c.description||'')}
      </div>
    </div>`).join('');
  return card('🏅 Certifications','certifications',`
    <div id="cert-list">${entries}</div>
    <button type="button" class="btn-sm add-entry" onclick="addCert()">+ Add Certification</button>
  `, true);
}

function removeCert(i){ data.certifications.splice(i,1); render(); }
function addCert(){
  if(!data.certifications) data.certifications=[];
  data.certifications.push({title:'',issuer:'',date:'',description:''});
  render();
  setTimeout(()=>document.getElementById('card-certifications').classList.remove('collapsed'),50);
}

function renderLanguages(){
  const langs = val('languages',[]);
  return card('🌐 Languages & Extras','languages',`
    ${field('Languages (one per line)','languages-raw',langs.join('\n'),'textarea','e.g. English: fluent')}
  `, true);
}

function renderExtras(){
  const ai = val('additional_info',[]);
  const interests = val('interests',[]);
  return card('ℹ️ Additional Info & Interests','extras',`
    ${field('Additional Info (one per line)','additional-raw',ai.join('\n'),'textarea','e.g. Driving license class B')}
    ${field('Interests (one per line)','interests-raw',interests.join('\n'),'textarea')}
  `, true);
}

function collectAllData(){
  // sync all simple fields
  document.querySelectorAll('input[id],[contenteditable="true"][id]').forEach(el=>{
    const id = el.id;
    if(id.startsWith('exp-')||id.startsWith('edu-')||id.startsWith('proj-')||id.startsWith('cert-')||id.startsWith('skill-')) return;
    set(id.replace(/__/g,'.'), getVal(id));
  });

  // sync education entries
  (data.education||[]).forEach((_,i)=>{
    if(!data.education[i]) return;
    data.education[i].institution = document.getElementById(`edu-inst-${i}`)?.value||'';
    data.education[i].degree      = document.getElementById(`edu-deg-${i}`)?.value||'';
    data.education[i].start       = document.getElementById(`edu-start-${i}`)?.value||'';
    data.education[i].end         = document.getElementById(`edu-end-${i}`)?.value||'';
    data.education[i].schwerpunkt = (document.getElementById(`edu-schwerpunkt-${i}`)?.value||'')
      .split(',')
      .map(s => s.trim())
      .filter(Boolean);
  });

  // sync project entries
  (data.projects||[]).forEach((_,i)=>{
    if(!data.projects[i]) return;
    data.projects[i].title       = document.getElementById(`proj-title-${i}`)?.value||'';
    data.projects[i].description = getVal(`proj-desc-${i}`);
  });

  // sync cert entries
  (data.certifications||[]).forEach((_,i)=>{
    if(!data.certifications[i]) return;
    data.certifications[i].title       = document.getElementById(`cert-title-${i}`)?.value||'';
    data.certifications[i].issuer      = document.getElementById(`cert-issuer-${i}`)?.value||'';
    data.certifications[i].date        = document.getElementById(`cert-date-${i}`)?.value||'';
    data.certifications[i].description = document.getElementById(`cert-desc-${i}`)?.value||'';
  });

  // sync exp entries
  (data.experience||[]).forEach((_,i)=>updateExp(i));

  // sync skills
  data.skills = getSkillCats();

  // sync languages
  data.languages = getVal('languages-raw').split('\n').map(s=>s.trim()).filter(Boolean);
  data.additional_info = getVal('additional-raw').split('\n').map(s=>s.trim()).filter(Boolean);
  data.interests = getVal('interests-raw').split('\n').map(s=>s.trim()).filter(Boolean);
}

function toast(msg, error=false){
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.className = error ? 'error' : '';
  el.style.display='block';
  setTimeout(()=>el.style.display='none', 3500);
}

function scrollToTop(){
  window.scrollTo({top: 0, behavior: 'smooth'});
}

function scrollToBottom(){
  window.scrollTo({top: document.documentElement.scrollHeight, behavior: 'smooth'});
}

function updateScrollFab(){
  const up = document.getElementById('scroll-up');
  const down = document.getElementById('scroll-down');
  if(!up || !down) return;
  const top = window.scrollY || document.documentElement.scrollTop || 0;
  const viewport = window.innerHeight || document.documentElement.clientHeight || 0;
  const height = document.documentElement.scrollHeight || 0;
  const atTop = top <= 8;
  const atBottom = top + viewport >= height - 8;
  up.hidden = atTop;
  down.hidden = atBottom;
}

async function saveOnly(){
  collectAllData();
  const r = await fetch('/api/save', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(data)});
  const res = await r.json();
  if(res.ok) toast('✓ Saved: ' + (res.file || currentJsonFile));
  else toast('✗ Save failed: ' + res.error, true);
}

async function buildPDF(){
  collectAllData();
  toast('Building PDF...');
  const r = await fetch('/api/build', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(data)});
  const res = await r.json();
  if(res.ok){
    toast('✓ Built from ' + (res.file || currentJsonFile));
  } else {
    toast('✗ Build failed: ' + res.error, true);
    console.error(res.log||'');
  }
}

loadData();
updateScrollFab();
window.addEventListener('scroll', updateScrollFab, {passive:true});
window.addEventListener('resize', updateScrollFab);
</script>
</body>
</html>"""


class Handler(http.server.BaseHTTPRequestHandler):
  def log_message(self, format, *args):
    pass  # suppress request logs

  def send_json(self, data, status=200):
    body = json.dumps(data, ensure_ascii=False).encode('utf-8')
    self.send_response(status)
    self.send_header('Content-Type', 'application/json; charset=utf-8')
    self.send_header('Content-Length', len(body))
    self.end_headers()
    self.wfile.write(body)

  def send_html(self, html):
    body = html.encode('utf-8')
    self.send_response(200)
    self.send_header('Content-Type', 'text/html; charset=utf-8')
    self.send_header('Content-Length', len(body))
    self.end_headers()
    self.wfile.write(body)

  def read_json_body(self):
    length = int(self.headers.get('Content-Length', 0))
    body = self.rfile.read(length)
    return json.loads(body.decode('utf-8'))

  def send_not_found(self):
    self.send_response(404)
    self.end_headers()

  def do_GET(self):
    path = urlparse(self.path).path

    if path == '/' or path == '/index.html':
      self.send_html(HTML_PAGE)
      return

    if path == '/api/config':
      files = ensure_active_json_file()
      self.send_json({'active_json_file': ACTIVE_JSON_FILE, 'files': files})
      return

    if path == '/api/data':
      self.send_json(read_active_json_data())
      return

    self.send_not_found()

  def do_POST(self):
    path = urlparse(self.path).path

    try:
      payload = self.read_json_body()
    except Exception as e:
      self.send_json({'ok': False, 'error': str(e)}, 400)
      return

    if path == '/api/select-json':
      ok, error = select_active_json_file(payload.get('file', ''))
      if not ok:
        self.send_json({'ok': False, 'error': error})
        return
      self.send_json({'ok': True, 'active_json_file': ACTIVE_JSON_FILE})
      return

    if path == '/api/save':
      try:
        write_active_json_data(payload)
        self.send_json({'ok': True, 'file': ACTIVE_JSON_FILE})
      except Exception as e:
        self.send_json({'ok': False, 'error': str(e)})
      return

    if path == '/api/build':
      try:
        write_active_json_data(payload)
        result = run_build_for_active_json()
        if result.returncode == 0:
          output_line = next(
            (l for l in result.stdout.splitlines() if l.startswith('Wrote') and '.pdf' in l),
            result.stdout.strip(),
          )
          self.send_json({'ok': True, 'output': output_line, 'file': ACTIVE_JSON_FILE})
        else:
          self.send_json({'ok': False, 'error': result.stderr or result.stdout, 'log': result.stdout})
      except subprocess.TimeoutExpired:
        self.send_json({'ok': False, 'error': f'Build timed out after {BUILD_TIMEOUT_SEC}s'})
      except Exception as e:
        self.send_json({'ok': False, 'error': str(e)})
      return

    self.send_not_found()


def main():
  global ACTIVE_JSON_FILE
  files = list_json_files()
  if not files:
    raise RuntimeError('No JSON files found in data/. Add at least one .json file.')
  if ACTIVE_JSON_FILE not in files:
    ACTIVE_JSON_FILE = files[0]

  server = http.server.HTTPServer(('127.0.0.1', PORT), Handler)
  url = f'http://127.0.0.1:{PORT}'
  print(f'CV Editor running at {url}')
  print(f'Editing: data/{ACTIVE_JSON_FILE}')
  print('Press Ctrl+C to stop.\n')
  threading.Timer(0.5, lambda: webbrowser.open(url)).start()
  try:
    server.serve_forever()
  except KeyboardInterrupt:
    print('\nStopped.')


if __name__ == '__main__':
  main()
