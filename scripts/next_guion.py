# Prints the path of the next script to film: the oldest pausa/guiones/*.json not yet listed in pausa/producidos.txt.
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
done = set(open(os.path.join(ROOT, "pausa", "producidos.txt")).read().split()) if os.path.exists(os.path.join(ROOT, "pausa", "producidos.txt")) else set()
g = sorted(f for f in os.listdir(os.path.join(ROOT, "pausa", "guiones")) if f.endswith(".json") and f[:-5] not in done)
if not g: sys.exit("no hay guiones pendientes")
print(os.path.join("pausa", "guiones", g[0]))
