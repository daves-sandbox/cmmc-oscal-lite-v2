import yaml, datetime, pathlib
from jinja2 import Environment, FileSystemLoader

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA, TPL, OUT = ROOT/"data", ROOT/"templates", ROOT/"out"

def load_yaml(name):
    with open(DATA / name, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def joined():
    catalog = load_yaml("catalog.yaml")["catalog"]
    impl = {i["control_id"]: i for i in load_yaml("implementations.yaml").get("implementations", [])}
    ev   = {e["control_id"]: e for e in load_yaml("evidence.yaml").get("evidence_registry", [])}
    rows = []
    for c in catalog:
        cid = c["control_id"]
        merged = {**c, **impl.get(cid, {})}
        merged["evidence"] = ev.get(cid, {}).get("evidence", [])
        rows.append(merged)
    return rows

def main():
    env = Environment(loader=FileSystemLoader(str(TPL)))
    tmpl = env.get_template("ssp.md.j2")
    rendered = tmpl.render(today=datetime.date.today(), controls=joined())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "ssp.md").write_text(rendered, encoding="utf-8")
    print("✅ Generated out/ssp.md")

if __name__ == "__main__":
    main()
