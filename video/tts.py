"""Voiceover per scene with ElevenLabs (with-timestamps), so captions follow the script text word by word.

Usage: python video/tts.py [scene numbers...]   (no args = all scenes; existing files are skipped)
The API key is read at run time from ELEVENLABS_API_KEY or from an env file given by ELEVEN_ENV_FILE; it is never printed or stored."""
import base64
import json
import os
import re
import sys
from pathlib import Path

import httpx

HERE = Path(__file__).resolve().parent
OUT = HERE / "audio"
VOICE = "IXejd9oWUr7aOiFdYwLK"  # "Hamzah Aijen (PVC)"
MODEL = "eleven_multilingual_v2"  # stable long-form narration with character timestamps
# Calm explainer read, not an ad: steadier than the Aijen ad settings (0.35 / 0.45).
SETTINGS = {"stability": 0.55, "similarity_boost": 0.8, "style": 0.15, "use_speaker_boost": True, "speed": 1.0}


def key():
    if os.environ.get("ELEVENLABS_API_KEY"):
        return os.environ["ELEVENLABS_API_KEY"]
    env = Path(os.environ.get("ELEVEN_ENV_FILE", ""))
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.startswith("ELEVENLABS_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"')
    sys.exit("ELEVENLABS_API_KEY not found")


def scenes():
    rows = [r for r in (HERE / "naskah.md").read_text(encoding="utf-8").splitlines() if re.match(r"\|\s*\d+\s*\|", r)]
    return {int(c[1]): c[3].strip() for c in (r.split("|") for r in rows)}


def words(text, al):
    """Group character timings into word timings (seconds)."""
    out, cur, start = [], "", None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                out.append({"w": cur, "s": round(start, 3), "e": round(prev_e, 3)})
            cur, start = "", None
            continue
        if start is None:
            start = s
        cur += ch
        prev_e = e
    if cur:
        out.append({"w": cur, "s": round(start, 3), "e": round(prev_e, 3)})
    return out


def main():
    OUT.mkdir(exist_ok=True)
    want = {int(a) for a in sys.argv[1:]} or None
    k = key()
    for n, text in scenes().items():
        mp3, js = OUT / f"s{n}.mp3", OUT / f"s{n}.json"
        if (want and n not in want) or (not want and mp3.exists()):
            continue
        r = httpx.post(f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE}/with-timestamps",
                       headers={"xi-api-key": k}, timeout=120,
                       json={"text": text, "model_id": MODEL, "voice_settings": SETTINGS, "language_code": "id"})
        if r.status_code != 200:
            sys.exit(f"scene {n}: HTTP {r.status_code} {r.text[:300]}")
        d = r.json()
        mp3.write_bytes(base64.b64decode(d["audio_base64"]))
        w = words(text, d["alignment"])
        js.write_text(json.dumps({"text": text, "words": w, "duration": w[-1]["e"] if w else 0}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"scene {n}: {w[-1]['e'] if w else 0:.1f} s, {len(w)} words")


if __name__ == "__main__":
    main()
