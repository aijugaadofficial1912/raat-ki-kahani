import json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
P = ROOT / "pending.json"
data = json.loads(P.read_text()) if P.exists() else {"episodes": []}

if "--mark-published" in sys.argv:
    eid = sys.argv[sys.argv.index("--mark-published") + 1]
    for ep in data["episodes"]:
        if ep["id"] == eid:
            ep["status"] = "published"
else:
    new = json.loads((ROOT / "output" / "last_episode.json").read_text())
    data["episodes"] = [e for e in data["episodes"] if e["id"] != new["id"]]
    data["episodes"].append(new)

P.write_text(json.dumps(data, indent=2))
print("pending.json updated, total:", len(data["episodes"]))
