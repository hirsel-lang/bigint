import json
import sys

with open(sys.argv[1], encoding="utf-8") as source:
    card = json.load(source)
# Newer hirsel wraps the card in the v2 command envelope.
card = card.get("result", card)

packages = card["packages"]
if len(packages) != 1 or packages[0]["id"] != "hirsel.ai/bigint@1":
    raise SystemExit("expected one packed bigint binding")
package = packages[0]["card"]
if package["verdict"] not in ("pure", []):
    raise SystemExit(f"package reached authority: {package['verdict']}")

modules = {"bigint", "biguint"}
seen_modules = set()
for export, reach in package["reached"].items():
    seen_modules.add(export.split("/", 1)[0])
    if reach["kinds"]:
        raise SystemExit(f"{export} reached authority: {reach['kinds']}")
    if reach["unresolved"] is not None or reach["contained"] or reach["provided"]:
        raise SystemExit(f"unexpected authority shape in {export}: {reach}")
if modules - seen_modules:
    raise SystemExit(f"missing audit modules: {sorted(modules - seen_modules)}")
print(f"{len(package['reached'])} exports audit pure")
