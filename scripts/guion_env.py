# Writes the narration and the voice settings of a script for the workflow:  python guion_env.py <guion.json>
# -> work/script.txt and lines for $GITHUB_ENV (VOICE_LANG, GEMINI_STYLE, GUION_NAME)
import json, os, sys
g = json.load(open(sys.argv[1], encoding="utf-8")); os.makedirs("work", exist_ok=True)
open("work/script.txt", "w", encoding="utf-8").write(g["texto"] + "\n")
style = {"ES": "Narra en español de España, con energía y ritmo de vídeo corto viral, como un narrador que cuenta un dato sorprendente",
         "MX": "Narra en español de México, con energía y ritmo de vídeo corto viral, como un narrador que cuenta un dato sorprendente",
         "US": "Narrate in American English with energy and the pace of a viral short video, like a narrator revealing a surprising fact",
         "UK": "Narrate in British English with energy and the pace of a viral short video, like a narrator revealing a surprising fact"}[g.get("mercado", "ES")]
name = os.path.basename(sys.argv[1])[:-5]
print(f"VOICE_LANG={g.get('idioma', 'es')}\nGEMINI_STYLE={style}\nGUION_NAME={name}\nGUION_PATH={sys.argv[1]}")
