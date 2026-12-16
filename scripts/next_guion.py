# Prints the path of the next script to film. Formats take turns: among the scripts not yet in pausa/producidos.txt,
# take the oldest one of the format that has the fewest videos so far.
import os, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); G = os.path.join(ROOT, "pausa", "guiones")
pp = os.path.join(ROOT, "pausa", "producidos.txt")
done = set(open(pp).read().split()) if os.path.exists(pp) else set()
fmt = {f[:-5]: json.load(open(os.path.join(G, f), encoding="utf-8")).get("formato", "rapido") for f in os.listdir(G) if f.endswith(".json")}
def usable(n):                             # daily videos: US English, written after the rebrand (no "Pausa" in the voice)
    d = json.load(open(os.path.join(G, n + ".json"), encoding="utf-8"))
    beats = d.get("beats"); txt = d.get("texto", "") + (beats if isinstance(beats, str) else json.dumps(beats, ensure_ascii=False))
    return d.get("mercado") == "US" and "pausa" not in txt.lower()
pending = sorted(n for n in fmt if n not in done and usable(n))
if "--count" in sys.argv: print(len(pending)); sys.exit(0)
if not pending: sys.exit("no hay guiones pendientes de EE. UU. con Saveout")
try:                                       # skip scripts written before the current shot rules (messy or slow openings)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from shotcheck import shot_errors
    def ok(n):
        d = json.load(open(os.path.join(G, n + ".json"), encoding="utf-8"))
        if isinstance(d.get("beats"), str): import ast; d["beats"] = ast.literal_eval(d["beats"])
        return not shot_errors(d)
    good = [n for n in pending if ok(n)]
    if good: pending = good
    else: print("ningún guion pendiente pasa las reglas de planos; uso el siguiente igualmente", file=sys.stderr)
except Exception as e: print("shotcheck no disponible:", e, file=sys.stderr)
made = {k: sum(1 for n in done if fmt.get(n) == k) for k in set(fmt.values())}
best = min(pending, key=lambda n: (made.get(fmt[n], 0), n))
print(os.path.join("pausa", "guiones", best + ".json"))
