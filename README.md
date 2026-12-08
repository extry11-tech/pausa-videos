# pausa-shorts

Vídeos cortos 3D de [Pausa](https://usepausa.app) hechos con Blender por código, renderizados gratis en GitHub Actions (repo público = minutos gratis).

- `pausa/script.txt` — guion (dato imposible → empeora → giro → resolución → frase final).
- `scripts/voice.py` — voz (Gemini TTS, Piper o ElevenLabs) + tiempos por palabra con Whisper; repite la toma si no se entiende.
- `scripts/make_pausa_tex.py` — pantallas del móvil.
- Workflow **short** (Actions → short → Run workflow): `mode=full` vídeo completo, `mode=test` una imagen por plano, `mode=voice` solo la voz. Todo sale en la rama `renders`.

El pack de escena (personajes, decorado y dirección de planos) está cifrado en `pack/pack.tgz.enc`; la clave está en el secreto `PACK_KEY`. Para editarlo: `PACK_KEY=... sh pack/unpack.sh`, cambiar, `sh pack/repack.sh`.

Secretos: `PACK_KEY`, `GEMINI_API_KEY` (voz; opcional `ELEVENLABS_API_KEY`). Variable opcional: `GEMINI_VOICE` (por defecto Fenrir).
