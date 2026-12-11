# Writes the next short automatically with Gemini (free API key): story + shot plan + checked numbers.
#   python scripts/write_script.py [--market ES|MX|US|UK] [--topic "..."]   (ES/MX in Spanish, US/UK in English)
# Output: pausa/guiones/<date>-<slug>.json (narration in "texto", shot plan in "beats", checked numbers in "cuentas").
# Rules it enforces (and retries until met): fixed 5-beat structure, 55-80 words, Pausa only in the resolution,
# every number is the result of a simple calculation that is re-checked here, no real brands, no invented statistics.
import os, sys, json, re, random, datetime, urllib.request, urllib.error, unicodedata, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = "https://generativelanguage.googleapis.com/v1beta"
KEY = os.environ["GEMINI_API_KEY"]; H = {"x-goog-api-key": KEY, "Content-Type": "application/json"}
def opt(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
MARKET = (opt("--market") or random.choice(["ES", "MX", "US", "UK"])).upper()
# currency symbol, currency in words, audience, narration language
CUR = {"ES": ("€", "euros", "España", "español de España"),
       "MX": ("$ MXN", "pesos", "México", "español de México"),
       "US": ("$", "dollars", "Estados Unidos", "inglés de Estados Unidos (American English)"),
       "UK": ("£", "pounds", "Reino Unido", "inglés británico (British English: takeaway, flat, pounds)")}[MARKET]
LANG = "en" if MARKET in ("US", "UK") else "es"

def slug(s):
    s = unicodedata.normalize("NFD", s.lower()); s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:50]

# ---- pick a topic not used yet
gdir = os.path.join(ROOT, "pausa", "guiones"); os.makedirs(gdir, exist_ok=True)
used = set()
for f in os.listdir(gdir):
    if f.endswith(".json"):
        try: g_ = json.load(open(os.path.join(gdir, f), encoding="utf-8")); used.add((g_["tema"], g_.get("mercado")))
        except Exception: pass
temas = [l.strip() for l in open(os.path.join(ROOT, "pausa", "temas.md"), encoding="utf-8") if l.strip() and not l.startswith("#")]
topic = opt("--topic") or next((t for t in temas if (t, MARKET) not in used), None) or random.choice(temas)
print("tema:", topic, "| mercado:", MARKET, flush=True)

# ---- format: rotate so every format gets tested (least used first), or --format
FORMATS = {
    "rapido": {"words": (55, 80), "shots": (8, 15), "pausa": "resolucion", "secs": "25",
        "escena": "En este formato corto usa uno o dos escenarios (p. ej. vuelve andando del trabajo por la calle y luego cocina, o solo el salón, o la oficina y la calle).",
        "reparto": "normalmente vacío (solo el/la protagonista).",
        "estructura": """1. dato_imposible: una cifra que parece imposible sobre el/la protagonista y el momento cotidiano que la causa (gancho en la primera frase, p. ej. "Elena se gastó dos mil euros por llegar cansada del trabajo").
2. empeora: el problema crece.
3. giro: se da cuenta (hace la cuenta).
4. resolucion: se pone un reto con Pausa (aquí y solo aquí aparece la palabra Pausa).
5. final: una frase corta con sorpresa."""},
    "historia": {"words": (110, 150), "shots": (15, 26), "pausa": "final", "secs": "45-55",
        "escena": "Usa VARIOS escenarios (tres o cuatro): la historia se mueve, p. ej. sale tarde de la oficina, vuelve andando a casa de noche, abre la nevera vacía en la cocina y se tira al sofá del salón a pedir la cena.",
        "reparto": "en aproximadamente la mitad de las historias incluye a su pareja y/o al hijo; da más vida a la escena.",
        "estructura": """Una HISTORIA completa con ritmo, como un mini-cortometraje narrado. La app solo aparece en los últimos 5 segundos.
1. dato_imposible: gancho en la primera frase con la cifra que parece imposible.
2. empeora: cuenta su vida cotidiana con detalles concretos (qué día, qué hora, qué pide, cómo se siente), el hábito se repite semana tras semana y la cifra va creciendo. Es la parte más larga.
3. giro: un momento concreto en el que se da cuenta (mira el extracto, alguien le pregunta, hace la cuenta) y la cifra real le impacta.
4. resolucion: decide cambiar por sí mismo/a con algo concreto y realista (cocinar dos noches, dejar algo preparado, pedir solo los viernes). Aquí NO aparece Pausa.
5. final: una o dos frases cortas (máximo 18 palabras) con el resultado en dinero ahorrado; aquí, y solo aquí, se menciona Pausa como la app con la que lo controla."""},
    "sin_app": {"words": (70, 110), "shots": (10, 18), "pausa": None, "secs": "30-40",
        "escena": "Usa dos o tres escenarios.",
        "reparto": "puede incluir pareja o hijo si encaja con la situación.",
        "estructura": """Una historia de curiosidad con giro final, SIN mencionar ninguna app en la narración (la marca solo sale en el cartel final del vídeo).
1. dato_imposible: gancho con la cifra que parece imposible.
2. empeora: cómo se acumula sin que se dé cuenta, con detalles cotidianos.
3. giro: el descubrimiento (la cuenta exacta).
4. resolucion: qué cambia él/ella, concreto y realista.
5. final: una frase corta con sorpresa o reflexión que deje pensando al espectador. No digas "Pausa" en ninguna parte del texto."""},
}
def fmt_counts():
    c = {k: 0 for k in FORMATS}
    for f in os.listdir(gdir):
        if f.endswith(".json"):
            try: c[json.load(open(os.path.join(gdir, f), encoding="utf-8")).get("formato", "rapido")] += 1
            except Exception: pass
    return c
FORMAT = opt("--format") or min(FORMATS, key=lambda k: (fmt_counts()[k], list(FORMATS).index(k)))
F = FORMATS[FORMAT]; print("formato:", FORMAT, flush=True)

# ---- model: newest "flash" text model the key can use (not tts / image / lite)
ms = json.load(urllib.request.urlopen(urllib.request.Request(f"{G}/models?pageSize=1000", headers=H)))["models"]
cands = [m["name"].split("/")[-1] for m in ms if "generateContent" in m.get("supportedGenerationMethods", [])
         and "flash" in m["name"] and not any(x in m["name"] for x in ("tts", "image", "live", "audio", "embedding"))]
def rank(n): return ("lite" not in n, [int(x) for x in re.findall(r"\d+", n)[:2]], "preview" not in n and "exp" not in n)
MODELS = ([os.environ["GEMINI_TEXT_MODEL"]] if os.environ.get("GEMINI_TEXT_MODEL") else []) + sorted(cands, key=rank, reverse=True)
MODEL = MODELS[0]; print("modelos:", MODELS[:4], flush=True)

SHOTS = ["general", "cara", "movil", "bolsa_cae", "bolsas_acumulan", "bolsas_desaparecen", "cifra", "tele", "camina", "ordenador", "nevera", "puerta", "come"]
PLACES = ["cocina", "salon", "calle", "oficina", "entrada"]
EXPR = ["neutral", "contenta", "susto", "preocupada", "aliviada", "feliz"]
SCHEMA = {
    "type": "object",
    "properties": {
        "titulo": {"type": "string"},
        "protagonista": {"type": "string", "description": "nombre de pila corriente del país"},
        "personaje": {"type": "string", "enum": ["mujer", "hombre", "madre_e_hijo"], "description": "quién sale en el vídeo 3D"},
        "reparto": {"type": "array", "items": {"type": "string", "enum": ["pareja", "hijo"]}, "description": "otras personas en escena (puede ir vacío)"},
        "hora": {"type": "string", "enum": ["dia", "noche"], "description": "si la historia pasa de día o de noche (afecta a la calle y la luz)"},
        "situacion": {"type": "string", "description": "el momento cotidiano que dispara el pedido, en una frase"},
        "supuestos": {"type": "string", "description": "precio por pedido y frecuencia de los que salen las cuentas"},
        "cuentas": {"type": "array", "items": {"type": "object", "properties": {
            "nombre": {"type": "string"}, "operacion": {"type": "string", "description": "solo números y + - * / ( ), p. ej. 20*3*52"},
            "resultado": {"type": "number"}}, "required": ["nombre", "operacion", "resultado"]}},
        "beats": {"type": "array", "items": {"type": "object", "properties": {
            "fase": {"type": "string", "enum": ["dato_imposible", "empeora", "giro", "resolucion", "final"]},
            "texto": {"type": "string", "description": "lo que dice el narrador en esta fase, tal cual"},
            "planos": {"type": "array", "items": {"type": "object", "properties": {
                "tipo": {"type": "string", "enum": SHOTS},
                "empieza_en": {"type": "string", "description": "la palabra EXACTA del texto de esta fase donde corta a este plano"},
                "expresion": {"type": "string", "enum": EXPR},
                "lugar": {"type": "string", "enum": PLACES},
                "quien": {"type": "string", "enum": ["protagonista", "pareja", "hijo"], "description": "a quién enfoca la cámara en planos de cara o cifra"},
                "cifra": {"type": "string", "description": "solo si tipo=cifra o movil: la cifra a mostrar, p. ej. 3.120 €"},
                "rotulo": {"type": "string", "description": "texto corto bajo la cifra o titular de la pantalla del móvil"}},
                "required": ["tipo", "empieza_en", "expresion", "lugar"]}}},
            "required": ["fase", "texto", "planos"]}},
        "descripcion_redes": {"type": "string", "description": "texto para la publicación, 1-2 frases + 3-5 hashtags"}},
    "required": ["titulo", "protagonista", "personaje", "situacion", "supuestos", "cuentas", "beats", "descripcion_redes"]}

PROMPT = f"""Eres guionista de vídeos cortos virales en 3D (estilo Zack D. Films) para Pausa, una app que ayuda a pedir MENOS comida a domicilio y ahorrar, con un reto mensual (pasar de N pedidos al mes a menos) que muestra el ahorro estimado. No prohíbe pedir: ayuda a pedir menos.

Escribe UN guion para {CUR[2]}. IDIOMA DEL GUION (texto, título, rótulos, cifras y descripción para redes): {CUR[3]}. Moneda: {CUR[1]} ({CUR[0]}). Tema: «{topic}».
El tema está en español solo como idea: adáptalo a la vida diaria de {CUR[2]} (costumbres, horarios, comidas típicas, precios).

La clave es que sea COTIDIANO: el dato imposible nace de un momento normal que le pasa a cualquiera (volver cansado del trabajo, un día de lluvia, el domingo con resaca, los niños con hambre, la noche de serie, no tener nada en la nevera…), no de un capricho raro. El espectador tiene que pensar "eso me pasa a mí".

Estructura obligatoria, 5 fases en este orden:
{F['estructura']}

Reglas:
- {F['words'][0]} a {F['words'][1]} palabras en total, frases cortas, para leer en voz alta en unos {F['secs']} segundos. Narrador en tercera persona.
- Cada cifra sale de una cuenta simple a partir de los supuestos (precio por pedido realista para {CUR[2].split(' (')[0]}, veces por semana o mes). Pon todas las cuentas en "cuentas" con la operación y el resultado exacto. Nada de estadísticas, estudios ni porcentajes "de la gente".
- Las cifras que se dicen en el texto van escritas con palabras, como se leerían ("tres mil ciento veinte euros" / "three thousand one hundred twenty dollars"). En pantalla ("cifra") van con dígitos y el formato del país (3.120 € / $3,120 / £3,120 / $3,120 MXN).
- No nombres marcas reales (ni apps de reparto, ni restaurantes, ni bancos).
- Nada de equivalencias que no estén en las cuentas ("un viaje", "un sueldo", "un coche"): solo cifras calculadas.
- Personaje: "mujer", "hombre" (adulto, p. ej. un padre que vuelve del trabajo) o "madre_e_hijo" (madre con su hijo pequeño). Varía. Nombre corriente del país, distinto cada vez; evita Lucía.
- Escenarios ("lugar" de cada plano): "calle" (vuelve andando a casa por la acera, con casas detrás), "oficina" (su puesto de trabajo FUERA de casa: está sentado con el portátil en la oficina), "cocina" (mesa donde se acumulan las bolsas) "salon" (sofá frente a la tele, mesa baja) y "entrada" (la puerta principal de casa). {F['escena']} EL PRINCIPIO ES UN AVANCE: los planos de "dato_imposible" enseñan exactamente lo que dice la voz en ese momento, como un adelanto del momento clave y con emoción fuerte, aunque la historia luego empiece antes. Si la frase habla de la nevera vacía: plano "nevera" y enseguida su "cara" con "susto"; si habla de lo que se gasta: "cifra" o "cara" con "susto" donde pide (sofá, cocina...). Nunca abras con un plano tranquilo de espaldas, andando o trabajando. A partir de "empeora" la historia va en orden y los planos siguen ese orden sin volver a un sitio ya dejado: si sale la oficina va primero (trabaja hasta tarde), luego la calle (vuelve andando a casa) y luego la casa (cocina / salón). Pon la oficina y la calle solo si la historia lo cuenta (no todo el mundo trabaja fuera).
- En la calle el personaje va andando (plano "camina"; también "cara", "cifra" o "movil" mientras camina). En la oficina está con el portátil (plano "ordenador" por encima del hombro; también "general", "cara", "movil"). En la entrada llama el repartidor: plano "puerta" (abre la puerta principal y el repartidor le da la bolsa; dale 3-4 segundos), y como mucho una "cara" justo después. Plano "come": se está comiendo una hamburguesa (en el sofá o en la cocina), ideal para el momento del gusto o del final. En la cocina puede abrir la nevera (plano "nevera": la abre y mira dentro; perfecto para "la nevera vacía"). En el salón está sentado en el sofá con el móvil; el plano "tele" enseña la tele encendiéndose (p. ej. "pone una serie y pide la cena").
- "hora": "noche" si vuelve tarde o es una cena (farolas encendidas); "dia" si no. Varía.
- La pareja y el hijo solo están en cocina y salón: en calle, oficina y entrada "quien" es siempre el protagonista. Las bolsas se acumulan en cocina, salón u oficina, nunca en la calle.
- "reparto": {F['reparto']} Si hay pareja o hijo, que la historia los mencione (p. ej. "su mujer le pregunta…", "los niños piden pizza") y usa "quien" para enfocarlos en algún plano de cara.
- Cada "cifra" que aparece en pantalla tiene que ser el resultado de una de las "cuentas" o un supuesto (precio por pedido).
- Tono: sorpresa y cercanía, sin culpar ni hablar de adicción.
- Si el formato menciona Pausa, se escribe siempre "Pausa" (es la marca, también en inglés).
- Planos: entre {F['shots'][0] + 1} y {F['shots'][1] - 1} en total, uno nuevo cada 1,5-2,5 segundos. Los planos de acción ("camina", "tele", "nevera", "ordenador", "come") necesitan al menos 4 palabras de texto antes del siguiente plano ("puerta" 8) para que se entienda lo que pasa; los cortes rápidos, con "cara" o "cifra". "empieza_en" es una palabra que aparece en el texto de esa fase. Usa "cifra" para mostrar en grande la cifra clave del dato imposible y del ahorro; "movil" para la app de pedidos, el extracto con lo gastado o (solo donde se menciona Pausa) la pantalla de Pausa; bolsas para mostrar pedidos que se acumulan o desaparecen.
"""

def check_calc(c):
    op = c["operacion"].replace(",", ".").replace("×", "*").replace("x", "*")
    if not re.fullmatch(r"[\d\.\s\+\-\*/\(\)]+", op): return f"operación no válida: {c['operacion']}"
    v = eval(op, {"__builtins__": {}})
    if abs(v - float(c["resultado"])) > 0.5: return f"cuenta mal: {c['operacion']} = {v}, no {c['resultado']}"
    return None

W_ = lambda w: re.sub(r"[^\wáéíóúñü'’]", "", w.lower())
# words that make an action shot fit the sentence it is under (the opening preview only shows what the voice says)
TALKS = {"nevera": ("nevera", "fridge", "refri", "refrigerador", "frigo", "empty", "vacía", "groceries", "compra"),
         "puerta": ("puerta", "door", "timbre", "doorbell", "repartidor", "rider", "delivery", "llega", "arrive"),
         "tele": ("tele", "tv", "serie", "series", "netflix", "show", "película", "movie", "sofá", "couch", "sofa"),
         "camina": ("andando", "camina", "calle", "vuelve", "volver", "regresa", "walk", "street", "home", "way back", "commute"),
         "ordenador": ("oficina", "trabajo", "trabaja", "office", "work", "desk", "portátil", "laptop"),
         "come": ("come", "comiendo", "cena", "cenar", "hamburguesa", "eat", "eating", "dinner", "burger", "bite")}
MIN_WORDS = {"camina": 4, "tele": 4, "nevera": 4, "ordenador": 4, "come": 4, "general": 3, "puerta": 8}

def shot_errors(d):
    errs = []; flat = []                       # (beat index, word index in the whole text) for every shot
    off = 0
    for bi, b in enumerate(d["beats"]):
        words = [W_(w) for w in b["texto"].split()]
        for p in b["planos"]:
            w = W_(p["empieza_en"])
            if w not in words: errs.append(f"plano en '{p['empieza_en']}' no está en la fase {b['fase']}"); continue
            flat.append((off + words.index(w), p, b))
        off += len(words)
    flat.sort(key=lambda x: x[0])
    for k, (i, p, b) in enumerate(flat):
        nxt = flat[k + 1][0] if k + 1 < len(flat) else off
        need = MIN_WORDS.get(p["tipo"], 0)
        if nxt - i < need:
            errs.append(f"el plano \"{p['tipo']}\" en '{p['empieza_en']}' dura solo {nxt - i} palabras: una acción necesita al menos {need} palabras "
                        f"antes del siguiente plano para que se entienda (los cortes rápidos, mejor con planos de cara o cifra)")
        if b["fase"] == "dato_imposible" and p["tipo"] in TALKS and not any(k_ in b["texto"].lower() for k_ in TALKS[p["tipo"]]):
            errs.append(f"el plano \"{p['tipo']}\" del principio no cuadra con lo que dice la voz ('{b['texto']}'): en el avance solo enseña lo que se dice; usa \"cara\" o \"cifra\"")
    return errs

def validate(d):
    errs = []
    fases = [b["fase"] for b in d["beats"]]
    if fases != ["dato_imposible", "empeora", "giro", "resolucion", "final"]: errs.append(f"fases {fases}")
    text = " ".join(b["texto"] for b in d["beats"]); n = len(text.split())
    if not F["words"][0] <= n <= F["words"][1]: errs.append(f"{n} palabras (tienen que ser {F['words'][0]}-{F['words'][1]})")
    for b in d["beats"]:
        if ("pausa" in b["texto"].lower()) != (b["fase"] == F["pausa"]):
            errs.append(f"'Pausa' tiene que ir solo en la fase {F['pausa']}" if F["pausa"] else "no se puede decir 'Pausa' en este formato")
    gp = d["beats"][0]["planos"] if d["beats"] else []
    if gp and (gp[0]["tipo"] in ("ordenador", "camina", "general", "tele", "bolsas_desaparecen") or not any(p["tipo"] in ("cara", "cifra") and p["expresion"] in ("susto", "preocupada") for p in gp)):
        errs.append('el avance del principio (dato_imposible) tiene que abrir con la acción clave o la cara, e incluir un plano "cara" o "cifra" con expresión "susto" o "preocupada"')
    if FORMAT == "historia":
        fin = next((b for b in d["beats"] if b["fase"] == "final"), None)
        if fin and len(fin["texto"].split()) > 18: errs.append("la fase final tiene más de 18 palabras")
    errs += shot_errors(d)
    np_ = sum(len(b["planos"]) for b in d["beats"])
    if not F["shots"][0] <= np_ <= F["shots"][1]: errs.append(f"{np_} planos (tienen que ser {F['shots'][0]}-{F['shots'][1]})")
    if not d["cuentas"]: errs.append("sin cuentas")
    for c in d["cuentas"]:
        e = check_calc(c)
        if e: errs.append(e)
    if re.search(r"\d", text): errs.append("cifras con dígitos en el texto hablado")
    allowed = {round(float(c["resultado"])) for c in d["cuentas"]}
    for c in d["cuentas"]: allowed |= {round(float(x)) for x in re.findall(r"\d+(?:\.\d+)?", c["operacion"].replace(",", "."))}
    for b in d["beats"]:
        for p in b["planos"]:
            if p.get("cifra") and re.search(r"\d", p["cifra"]):
                c2 = re.sub(r"[.,](?=\d{3}(?!\d))", "", p["cifra"])          # drop thousands separators (3.120 / 15,600)
                v = round(float(re.search(r"\d+(?:[.,]\d+)?", c2).group().replace(",", ".")))
                if v > 31 and v not in allowed: errs.append(f"cifra en pantalla {p['cifra']} no sale de las cuentas")
    return errs, text

feedback = ""; mi = 0
for attempt in range(1, 15):
    MODEL = MODELS[mi % len(MODELS)]
    body = {"contents": [{"parts": [{"text": PROMPT + feedback}]}],
            "generationConfig": {"responseMimeType": "application/json", "responseSchema": SCHEMA, "temperature": 0.9}}
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"{G}/models/{MODEL}:generateContent", data=json.dumps(body).encode(), headers=H), timeout=180))
    except urllib.error.HTTPError as e:
        print("gemini", MODEL, e.code, e.read()[:120], flush=True)
        if e.code in (429, 500, 503): mi += 1                 # busy or out of quota: try the next model
        time.sleep(15 if mi % len(MODELS) else 60); continue
    except (TimeoutError, OSError) as e:
        print("gemini", MODEL, "timeout/red:", e, flush=True); mi += 1; continue
    d = json.loads(r["candidates"][0]["content"]["parts"][0]["text"])
    errs, text = validate(d)
    print(f"intento {attempt}: {'OK' if not errs else '; '.join(errs)}", flush=True)
    if not errs: break
    feedback = "\n\nTu intento anterior no valía por esto, corrígelo: " + "; ".join(errs)
else:
    sys.exit("no salió un guion válido (Gemini saturado o guiones inválidos)")

rep_ = set(d.get("reparto") or []) | ({"hijo"} if d.get("personaje") == "madre_e_hijo" else set())
for b in d["beats"]:
    for p in b["planos"]:
        if p.get("quien", "protagonista") not in ({"protagonista"} | rep_): p["quien"] = "protagonista"
        if p.get("tipo") == "movil": p["quien"] = "protagonista"
        t_ = p.get("tipo")
        if t_ == "camina": p["lugar"] = "calle"
        if t_ == "ordenador": p["lugar"] = "oficina"
        if t_ == "tele": p["lugar"] = "salon"
        if t_ == "nevera": p["lugar"] = "cocina"; p["quien"] = "protagonista"
        if t_ == "puerta": p["lugar"] = "entrada"
        if p.get("lugar") == "entrada" and t_ not in ("puerta", "cara", "cifra"): p["lugar"] = "cocina"
        if t_ == "come" and p.get("lugar") not in ("salon", "cocina"): p["lugar"] = "salon"
        if p.get("lugar") == "entrada": p["quien"] = "protagonista"
        if p.get("lugar") in ("calle", "oficina", "entrada"): p["quien"] = "protagonista"
        if p.get("lugar") == "calle" and t_.startswith("bolsa"): p["lugar"] = "cocina"
d.update({"formato": FORMAT, "tema": topic, "mercado": MARKET, "idioma": LANG, "modelo": MODEL, "fecha": datetime.date.today().isoformat(), "texto": text})
name = f"{d['fecha']}-{slug(d['titulo'])}"
json.dump(d, open(os.path.join(gdir, name + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
# (pausa/script.txt stays the Lucía short until the generic director reads these plans)
print("\nGUION", name, "\n" + text, "\n\ncuentas:", "; ".join(f"{c['nombre']}: {c['operacion']} = {c['resultado']}" for c in d["cuentas"]))
gh_out = os.environ.get("GITHUB_OUTPUT")
if gh_out: open(gh_out, "a").write(f"name={name}\n")
