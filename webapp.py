import os, pathlib, subprocess, datetime, yaml
from flask import Flask, render_template_string, redirect, url_for, flash, request

ROOT = pathlib.Path(__file__).resolve().parent
DATA, OUT = ROOT/"data", ROOT/"out"

app = Flask(__name__)
app.secret_key = "dev-only"

def load_yaml(name):
    with open(DATA / name, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def save_yaml(name, obj):
    with open(DATA / name, "w", encoding="utf-8") as f:
        yaml.safe_dump(obj, f, sort_keys=False)

def index_rows():
    catalog = load_yaml("catalog.yaml")["catalog"]
    impl = {i["control_id"]: i for i in load_yaml("implementations.yaml").get("implementations", [])}
    ev = {e["control_id"]: e for e in load_yaml("evidence.yaml").get("evidence_registry", [])}
    rows = []
    for c in catalog:
        cid = c["control_id"]
        merged = {**c, **impl.get(cid, {})}
        merged["evidence"] = ev.get(cid, {}).get("evidence", [])
        rows.append(merged)
    return rows

BASE = """<!doctype html><meta charset="utf-8">
<style>
body{font:16px system-ui; background:#0b1020; color:#e8ebff; margin:0}
.wrap{max-width:1000px; margin:auto; padding:20px}
a{color:#9ec1ff; text-decoration:none}
.btn{background:#253156;border:1px solid #415189;color:#e8ebff;padding:8px 12px;border-radius:10px;cursor:pointer}
.card{background:#121834;border:1px solid #2a3669;padding:16px;border-radius:14px;margin:12px 0}
.grid{display:grid;gap:12px}.grid-3{grid-template-columns:2fr 1fr 1fr}
input,textarea{width:100%;padding:10px;border-radius:10px;border:1px solid #2a3669;background:#0f1530;color:#e8ebff}
.flash{background:#0b6b36;border:1px solid #1fa15b;padding:8px 12px;border-radius:10px;margin:10px 0}
.warn{background:#6b3a0b;border-color:#a1661f}
pre{white-space:pre-wrap}
.badge{display:inline-block;padding:2px 8px;border-radius:999px;border:1px solid #415189;margin-left:8px}
.muted{opacity:.8}
header{display:flex;justify-content:space-between;align-items:center;margin:10px 0}
</style>
<div class="wrap">
<header>
  <h2>🧭 CMMC OSCAL-Lite</h2>
  <div>
    <form method="post" action="{{ url_for('generate_ssp') }}" style="display:inline"><button class="btn">⚙️ Generate SSP</button></form>
    <a class="btn" href="{{ url_for('view_ssp') }}">📄 View SSP</a>
  </div>
</header>
{% with messages = get_flashed_messages(with_categories=true) %}
  {% for cat,msg in messages %}<div class="flash {{ 'warn' if cat=='warn' else '' }}">{{ msg }}</div>{% endfor %}
{% endwith %}
{{ body|safe }}
</div>
"""

@app.route("/")
def index():
    rows = index_rows()
    items = []
    for r in rows:
        ev_summary = ", ".join([f"{e.get('type')} – {e.get('file')} ({e.get('date','TBD')})" for e in r.get("evidence",[])]) or "None"
        items.append(f"""
        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:flex-start">
            <div>
              <strong>{r['control_id']}</strong>
              <span class="badge">{r.get('family','')}</span>
              <div class="muted" style="margin-top:4px">{r.get('objective','')}</div>
            </div>
            <div style="display:flex;gap:8px">
              <a class="btn" href="{ url_for('edit_control', control_id=r['control_id']) }">✏️ Edit</a>
              <a class="btn" href="{ url_for('edit_evidence', control_id=r['control_id']) }">📎 Evidence</a>
            </div>
          </div>
          <div class="grid grid-3" style="margin-top:12px">
            <div><div class="muted"><strong>Policy:</strong> {r.get('policy','[TBD]')}</div></div>
            <div><div class="muted"><strong>Status:</strong> {r.get('implementation_status','[TBD]')}</div></div>
            <div><div class="muted"><strong>Owner:</strong> {r.get('responsible_office','[TBD]')}</div></div>
          </div>
          <div class="muted" style="margin-top:8px"><strong>Evidence:</strong> {ev_summary}</div>
        </div>""")
    body = "\n".join(items) or "<p>No controls.</p>"
    return render_template_string(BASE, body=body)

@app.route("/control/<control_id>", methods=["GET","POST"])
def edit_control(control_id):
    impl = load_yaml("implementations.yaml")
    impl_list = impl.get("implementations", [])
    found = next((i for i in impl_list if i["control_id"] == control_id), None)
    if not found:
        found = {"control_id": control_id, "policy":"", "procedure":"", "implementation_status":"", "responsible_office":""}
        impl_list.append(found); impl["implementations"] = impl_list

    if request.method == "POST":
        found["policy"] = request.form.get("policy","").strip()
        found["procedure"] = request.form.get("procedure","").strip()
        found["implementation_status"] = request.form.get("implementation_status","").strip()
        found["responsible_office"] = request.form.get("responsible_office","").strip()
        save_yaml("implementations.yaml", impl); flash(f"Saved {control_id}"); return redirect(url_for("index"))

    body = f"""
    <form method="post" class="card">
      <h3>✏️ Edit {control_id}</h3>
      <label>Policy</label><textarea name="policy" rows="4">{found.get('policy','')}</textarea>
      <label>Procedure</label><textarea name="procedure" rows="4">{found.get('procedure','')}</textarea>
      <div class="grid grid-3">
        <div><label>Status</label><input name="implementation_status" value="{found.get('implementation_status','')}"></div>
        <div><label>Responsible Office</label><input name="responsible_office" value="{found.get('responsible_office','')}"></div>
        <div style="display:flex;align-items:end;gap:8px">
          <button class="btn" type="submit">💾 Save</button>
          <a class="btn" href="{ url_for('index') }">← Back</a>
        </div>
      </div>
    </form>
    """
    return render_template_string(BASE, body=body)

@app.route("/control/<control_id>/evidence", methods=["GET","POST"])
def edit_evidence(control_id):
    ev = load_yaml("evidence.yaml")
    registry = ev.setdefault("evidence_registry", [])
    entry = next((e for e in registry if e["control_id"] == control_id), None)
    if not entry:
        entry = {"control_id": control_id, "evidence": []}
        registry.append(entry)

    if request.method == "POST":
        etype = request.form.get("type","").strip()
        efile = request.form.get("file","").strip()
        edate = request.form.get("date","").strip() or datetime.date.today().isoformat()
        if etype and efile:
            entry["evidence"].append({"type": etype, "file": efile, "date": edate})
            save_yaml("evidence.yaml", ev); flash(f"Added evidence to {control_id}")
            return redirect(url_for("edit_evidence", control_id=control_id))
        else:
            flash("Type and File are required","warn")

    items = entry.get("evidence", [])
    rows = "".join([f"<li>{i.get('type')} – {i.get('file')} ({i.get('date','TBD')})</li>" for i in items]) or "<li>None</li>"
    body = f"""
    <div class="card"><h3>📎 Evidence for {control_id}</h3><ul>{rows}</ul></div>
    <form method="post" class="card">
      <div class="grid grid-3">
        <div><label>Type</label><input name="type" placeholder="screenshot/log/policy_doc"></div>
        <div><label>File</label><input name="file" placeholder="path-or-filename.ext"></div>
        <div><label>Date</label><input name="date" placeholder="YYYY-MM-DD"></div>
      </div>
      <button class="btn" type="submit">➕ Add Evidence</button>
      <a class="btn" href="{ url_for('index') }" style="margin-left:8px">← Back</a>
    </form>
    """
    return render_template_string(BASE, body=body)

@app.route("/generate", methods=["POST"])
def generate_ssp():
    try:
        subprocess.check_call(["python", str(ROOT/"scripts"/"generate_ssp.py")])
        flash("SSP generated into out/ssp.md")
    except subprocess.CalledProcessError as e:
        flash(f"Generation failed: {e}", "warn")
    return redirect(url_for("index"))

@app.route("/ssp")
def view_ssp():
    p = OUT/"ssp.md"
    if not p.exists():
        flash("No SSP yet — click Generate SSP.")
        return redirect(url_for("index"))
    txt = p.read_text(encoding="utf-8")
    body = f"<h3>SSP Output</h3><div class='card'><pre>{txt}</pre></div><p><a class='btn' href='{url_for('index')}'>← Back</a></p>"
    return render_template_string(BASE, body=body)

if __name__ == "__main__":
    app.run(debug=True, port=int(os.environ.get("PORT",5000)))
