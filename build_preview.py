"""Build a portable, offline UI demonstration from the real UI."""
from pathlib import Path
root = Path(__file__).resolve().parent
static = root / "app" / "static"
html = (static / "index.html").read_text(encoding="utf-8")
html = html.replace('<link rel="stylesheet" href="/style.css">', '<style>' + (static / "style.css").read_text(encoding="utf-8") + '</style>')
html = html.replace('<script src="/app.js" defer></script>', '')
shim = (static / "preview-api.js").read_text(encoding="utf-8")
js = (static / "app.js").read_text(encoding="utf-8")
# The portable preview has no authentication server. Offer role selection directly.
start = js.index('function login()')
end = js.index('function shell(', start)
js = js[:start] + """
function login(){
 root.innerHTML='<main class="login"><div class="login-card"><div class="brandmark">E</div><p class="eyebrow">EDMO 360 · OFFLINE PREVIEW</p><h1>Campaign Planner</h1><p class="muted">Explore the fictional Connected University workspace. No password is needed for this preview.</p><form id="login"><label>Demo role<select name="role"><option value="marketing">Marketing</option><option value="advisor">Admissions advisor</option></select></label><button class="primary">Enter workspace '+icon('arrow')+'</button></form><small>Preview mode · Changes are stored in this browser when storage is available.</small></div></main>';
}
""" + js[end:]
# Replace network calls in the preview only.
start = js.index('async function api(')
end = js.index('let noticeTimer;', start)
js = js[:start] + 'async function api(path,body){const r=await previewFetch("/api"+path,body===undefined?{}:{method:"POST",body:JSON.stringify(body)});const data=await r.json();if(!r.ok)throw Error(data.error);return data;}\n' + js[end:]
html = html.replace('</body>', '<script>' + shim + '\n' + js + '</script></body>')
(root / "preview.html").write_text(html, encoding="utf-8")
print("Created preview.html")
