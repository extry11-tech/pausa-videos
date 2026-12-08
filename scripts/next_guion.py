# Prints the path of the next script to film. Formats take turns: among the scripts not yet in pausa/producidos.txt,
# take the oldest one of the format that has the fewest videos so far.
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.join(ROOT, "pausa", "guiones")
pp = os.path.join(ROOT, "pausa", "producidos.txt")
done = set(open(pp).read().split()) if os.path.exists(pp) else set()
fmt = {f[:-5]: json.load(open(os.path.join(G, f), encoding="utf-8")).get("formato", "rapido") for f in os.listdir(G) if f.endswith(".json")}
pending = sorted(n for n in fmt if n not in done)
if not pending: sys.exit("no hay guiones pendientes")
made = {k: sum(1 for n in done if fmt.get(n) == k) for k in set(fmt.values())}
best = min(pending, key=lambda n: (made.get(fmt[n], 0), n))
print(os.path.join("pausa", "guiones", best + ".json"))
