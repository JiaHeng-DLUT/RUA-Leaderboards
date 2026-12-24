"""Run python3 .github/training/build.py SITE_DIR after building the static site."""
import json
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
assets = Path(sys.argv[1]) / "assets"
entry, = assets.glob("index-*.js")
training = {}
for path in sorted((here.parents[1] / "data").glob("*/agents.json")):
    agents = json.loads(path.read_text(encoding="utf-8"))
    training[path.parent.name] = {a["id"]: a.get("training", {}) for a in agents}

module = "const training = " + json.dumps(training, indent=2) + ";\n\n"
module += (here / "columns.js").read_text(encoding="utf-8")
(assets / "training-columns.js").write_text(module, encoding="utf-8")
hook = 'import "./training-columns.js";\n'
if not entry.read_bytes().startswith(hook.encode()):
    entry.write_bytes(hook.encode() + entry.read_bytes())
