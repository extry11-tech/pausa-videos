# Checks on a script's shot list, shared by write_script.py (rejects and retries) and next_guion.py (skips old scripts).
import re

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
    if d["beats"] and len(d["beats"][0]["planos"]) < 3:
        errs.append("el principio (dato_imposible) necesita al menos 3 planos rápidos")
    for k, (i, p, b) in enumerate(flat):
        nxt = flat[k + 1][0] if k + 1 < len(flat) else off
        need = MIN_WORDS.get(p["tipo"], 0)
        if nxt - i < need:
            errs.append(f"el plano \"{p['tipo']}\" en '{p['empieza_en']}' dura solo {nxt - i} palabras: una acción necesita al menos {need} palabras "
                        f"antes del siguiente plano para que se entienda (los cortes rápidos, mejor con planos de cara o cifra)")
        if b["fase"] == "dato_imposible" and nxt - i < 2:
            errs.append(f"los planos del principio en '{p['empieza_en']}' están demasiado juntos y se funden en uno: sepáralos al menos 2 palabras")
        if b["fase"] == "dato_imposible" and nxt - i > 8:
            errs.append(f"el principio se queda {nxt - i} palabras en el mismo plano (desde '{p['empieza_en']}'): el gancho necesita 3 cortes rápidos, "
                        f"un plano nuevo cada 2-8 palabras (cara de susto, cifra, otra cara)")
        if b["fase"] == "dato_imposible" and p["tipo"] in TALKS and not any(k_ in b["texto"].lower() for k_ in TALKS[p["tipo"]]):
            errs.append(f"el plano \"{p['tipo']}\" del principio no cuadra con lo que dice la voz ('{b['texto']}'): en el avance solo enseña lo que se dice; usa \"cara\" o \"cifra\"")
    return errs

