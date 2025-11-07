import yaml, datetime, pathlib
from jinja2 import Environment, FileSystemLoader

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TEMPLATES = ROOT / "templates"
OUT = ROOT / "out"

def load_yaml(name):
    with open(DATA / name, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def join_rows():
    catalog = load_yaml("catalog.yaml")["catalog"]
    impl_index = {i["control_id"]: i for i in load_yaml("implementations.yaml").get("implementations", [])}
    ev_index   = {e["control_id"]: e for e in load_yaml("evidence.yaml").get("evidence_registry", [])}
    rows = []
    for c in catalog:
        cid = c["control_id"]
        merged = {**c, **impl_index.get(cid, {})}
        merged["evidence"] = ev_index.get(cid, {}).get("evidence", [])
        rows.append(merged)
    return rows

def main():
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)))
    tmpl = env.get_template("ssp.md.j2")
    rendered = tmpl.render(today=datetime.date.today(), controls=join_rows())
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT / "ssp.md").write_text(rendered, encoding="utf-8")
    print("✅ Generated out/ssp.md")

if __name__ == "__main__":
    main()
