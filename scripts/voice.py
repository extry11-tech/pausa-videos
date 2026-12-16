# Voice + per-word timings.
#   python voice.py <script.txt> <out_dir> [--engine piper|eleven|fake]
# Writes <out_dir>/vo.wav and <out_dir>/words.json = [{"w": word as written in the script, "s": start, "e": end}, ...]
# The script words are kept exactly (captions use them); times come from Whisper, aligned word by word.
import sys, os, json, wave, re, unicodedata, difflib, urllib.request, subprocess

script_path, out = sys.argv[1], sys.argv[2]
engine = sys.argv[sys.argv.index("--engine") + 1] if "--engine" in sys.argv else "piper"
os.makedirs(out, exist_ok=True)
text = open(script_path, encoding="utf-8").read().strip()
words = text.split()
wav = os.path.join(out, "vo.wav")

def norm(w):
    w = unicodedata.normalize("NFD", w.lower())
    return re.sub(r"[^a-z0-9]", "", "".join(c for c in w if unicodedata.category(c) != "Mn"))

if engine == "fake":                       # local tests without network: silence + 2.8 words/s
    dur = len(words) / 2.8 + 0.5
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(22050); wf.writeframes(b"\0\0" * int(dur * 22050))
    t = 0.25; res = []
    for w in words:
        d = 0.18 + 0.045 * len(w); res.append({"w": w, "s": round(t, 3), "e": round(t + d, 3)}); t += d + (0.35 if w[-1] in ".:!…" else 0.04)
    json.dump(res, open(os.path.join(out, "words.json"), "w"), ensure_ascii=False, indent=1); print("fake voice", res[-1]["e"]); sys.exit()

def synth_and_hear():
    global raw
    if engine == "piper":
        try: from piper_tts import PiperVoice, SynthesisConfig
        except ImportError: from piper import PiperVoice, SynthesisConfig
        name = os.environ.get("PIPER_VOICE", "es_ES-davefx-medium")
        lang, rest = name.split("-", 1); spk, q = rest.rsplit("-", 1)
        md = os.path.join(out, "piper"); os.makedirs(md, exist_ok=True)
        base = f"https://huggingface.co/rhasspy/piper-voices/resolve/main/{lang.split('_')[0]}/{lang}/{spk}/{q}/{name}"
        for ext in (".onnx", ".onnx.json"):
            p = os.path.join(md, name + ext)
            if not os.path.exists(p): urllib.request.urlretrieve(base + ext, p)
        v = PiperVoice.load(os.path.join(md, name + ".onnx"))
        raw = os.path.join(out, "vo_raw.wav")
        with wave.open(raw, "wb") as wf:
            v.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=float(os.environ.get("PIPER_SPEED", "0.88")), sentence_silence=0.12))
    elif engine == "eleven":
        key = os.environ["ELEVENLABS_API_KEY"]; vid = os.environ.get("ELEVEN_VOICE_ID", "")
        req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128",
                                     data=json.dumps({"text": text, "model_id": "eleven_multilingual_v2"}).encode(),
                                     headers={"xi-api-key": key, "Content-Type": "application/json"})
        raw = os.path.join(out, "vo_raw.mp3"); open(raw, "wb").write(urllib.request.urlopen(req).read())
    elif engine == "gemini":
        # Gemini TTS (free API key from Google AI Studio). Picks the newest *flash*TTS model the key can use.
        import base64, time
        key = os.environ["GEMINI_API_KEY"]; H = {"x-goog-api-key": key, "Content-Type": "application/json"}
        G = "https://generativelanguage.googleapis.com/v1beta"
        model = os.environ.get("GEMINI_TTS_MODEL") or None
        if not model:
            ms = json.load(urllib.request.urlopen(urllib.request.Request(f"{G}/models?pageSize=1000", headers=H)))["models"]
            tts = [m_["name"].split("/")[-1] for m_ in ms if "tts" in m_["name"].lower()]
            def rank(n): return ("flash" in n, "lite" not in n, [int(x) for x in re.findall(r"\d+", n)[:2]], "preview" not in n)
            model = sorted(tts, key=rank)[-1]
        style = os.environ.get("GEMINI_STYLE") or ("Narra en español de España, con energía y ritmo de vídeo corto viral, como un narrador que cuenta un dato sorprendente")
        # retakes ask differently: the full style line can leak into the audio, a short one less, none never
        style = [style, "Say energetically, like a viral short-video narrator", None][(TAKE - 1) % 3]
        body = {"contents": [{"parts": [{"text": f"{style}:\n\n{text}" if style else text}]}],
                "generationConfig": {"responseModalities": ["AUDIO"],
                                     "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": os.environ.get("GEMINI_VOICE") or "Fenrir"}}}}}
        for attempt in range(4):
            try:
                r_ = json.load(urllib.request.urlopen(urllib.request.Request(f"{G}/models/{model}:generateContent", data=json.dumps(body).encode(), headers=H), timeout=300))
                break
            except urllib.error.HTTPError as e:
                print("gemini", model, e.code, e.read()[:300]);
                if attempt == 3 or e.code not in (429, 500, 503): raise
                time.sleep(30 * (attempt + 1))
        part = r_["candidates"][0]["content"]["parts"][0]["inlineData"]
        pcm = base64.b64decode(part["data"]); mime = part.get("mimeType", ""); print("gemini audio", mime, len(pcm), "bytes")
        rate = int(re.search(r"rate=(\d+)", mime).group(1)) if "rate=" in mime else 24000
        raw = os.path.join(out, "vo_raw.wav")
        if pcm[:4] == b"RIFF": open(raw, "wb").write(pcm)            # already a WAV file
        else:
            with wave.open(raw, "wb") as wf: wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(rate); wf.writeframes(pcm)
        print("gemini model", model)
    else:
        sys.exit("engine?")

    return hear()

def preamble(heard):
    """Heard words before the first script word: >0 means the TTS read its style instruction aloud."""
    B_ = [norm(h[0]) for h in heard]
    m_ = [b for b in difflib.SequenceMatcher(None, A, B_, autojunk=False).get_matching_blocks() if b.size >= 3]
    return m_[0].b if m_ else 0

def cut_preamble(heard, n):
    """Cut the raw take at the pause after the read-aloud instruction. Whisper's times for that part are
    unreliable (it squashes the first script words into it), so cut at a real silence, then listen again."""
    guess = heard[n - 1][2]
    log = subprocess.run(["ffmpeg", "-i", raw, "-af", "silencedetect=n=-35dB:d=0.3", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    gaps = [(float(b), float(d)) for b, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)]
    gaps = [g for g in gaps if 1.0 < g[0] < guess + 8] or [(guess, 0)]
    cut = max(gaps, key=lambda g: g[1])[0] - 0.1            # the instruction ends in the longest early pause
    tmp = raw + ".cut.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{max(0, cut):.3f}", "-i", raw, tmp], check=True)
    os.replace(tmp, raw); print(f"cut {cut:.2f}s of read-aloud instruction ({n} words)")
    return hear()

def hear():
    # loudness-normalised mono 44.1k for the video, 16k copy for Whisper
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-15:TP=-1.5:LRA=7", "-ar", "44100", "-ac", "1", wav], check=True)
    w16 = os.path.join(out, "vo16.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ar", "16000", "-ac", "1", w16], check=True)

    from faster_whisper import WhisperModel
    m = WhisperModel(os.environ.get("WHISPER_MODEL", "small"), device="cpu", compute_type="int8")
    import numpy as np                                     # pass samples directly: faster-whisper's PyAV loader breaks on new PyAV
    with wave.open(w16) as wf: audio = np.frombuffer(wf.readframes(wf.getnframes()), np.int16).astype(np.float32) / 32768
    segs, _ = m.transcribe(audio, language=os.environ.get("VOICE_LANG", "es"), word_timestamps=True, initial_prompt=text)
    heard = [(x.word.strip(), x.start, x.end) for s in segs for x in s.words]
    json.dump(heard, open(os.path.join(out, "whisper.json"), "w"), ensure_ascii=False, indent=1)
    print("heard:", " ".join(h[0] for h in heard)[:900])
    return heard

A = [norm(w) for w in words]
LAST = 6
for take in range(1, LAST + 1):
    TAKE = take
    heard = synth_and_hear()
    n = preamble(heard)
    if n >= 3:
        heard = cut_preamble(heard, n); n = preamble(heard)
        if n >= 3 and take < LAST: print(f"take {take}: instruction still audible, new take", flush=True); continue
    # Whisper can skip speech that is not in the script (the TTS reading its instruction mid-take): it then stretches
    # one word over that stretch, and the captions freeze on it. A real word never lasts this long: new take.
    longest = max((h[2] - h[1] for h in heard), default=0)
    if longest > 1.3 and take < LAST: print(f"take {take}: a word lasts {longest:.1f}s (unscripted speech), new take", flush=True); continue
    B = [norm(h[0]) for h in heard]
    ok = sum(b.size for b in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks()) / len(A)
    print(f"take {take}: Whisper understood {ok:.0%} of the script", flush=True)
    if ok >= 0.85 or engine in ("piper", "fake"): break
else:
    sys.exit("the TTS kept producing unintelligible audio - try again later or another voice")


# align script words to heard words; unmatched script words are spread between their matched neighbours
times = [None] * len(words)
for blk in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks():
    for k in range(blk.size): times[blk.a + k] = (heard[blk.b + k][1], heard[blk.b + k][2])
total = heard[-1][2] if heard else len(words) / 2.8
i = 0
while i < len(words):
    if times[i] is None:
        j = i
        while j < len(words) and times[j] is None: j += 1
        # leading words Whisper misheard ("Margos" for "Marcos"): place them just before the first matched word,
        # not from 0 - otherwise a read-aloud style preamble survives and the first shot drags on for seconds
        t0 = times[i - 1][1] if i > 0 else (max(0.1, times[j][0] - 0.38 * (j - i)) if j < len(words) else 0.1)
        t1 = times[j][0] if j < len(words) else total
        n = j - i; step = (t1 - t0) / n
        for k in range(n): times[i + k] = (t0 + step * k, t0 + step * (k + 1))
        i = j
    else: i += 1
# some TTS models read the style line aloud first: cut everything before the first script word
lead = times[0][0] - 0.15
if lead > 0.5:
    tmp = wav + ".tmp.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{lead:.3f}", "-i", wav, tmp], check=True); os.replace(tmp, wav)
    times = [(a - lead, b - lead) for a, b in times]; print(f"trimmed {lead:.2f}s of preamble")
# ...and some add an extra line after the script: cut everything after the last script word
tmp = wav + ".tmp.wav"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-t", f"{times[-1][1] + 0.35:.3f}", tmp], check=True); os.replace(tmp, wav)
res = [{"w": w, "s": round(a, 3), "e": round(b, 3)} for w, (a, b) in zip(words, times)]
json.dump(res, open(os.path.join(out, "words.json"), "w"), ensure_ascii=False, indent=1)
matched = sum(1 for blk in difflib.SequenceMatcher(None, A, B, autojunk=False).get_matching_blocks() for _ in range(blk.size))
print(f"voice {engine}: {len(words)} words, {matched} matched by Whisper, ends {res[-1]['e']:.2f}s")
