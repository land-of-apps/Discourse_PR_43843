#!/usr/bin/env python3
"""ElevenLabs voiceover for a Showcase Studio showcase, one file per caption.
Pads each line, pins each caption's durationMs to its audio, joins one synced track,
and sets meta.soundtrack. usage: eleven_vo.py <showcase dir> <voice_id> [track name]
Key comes from $ELEVEN_API_KEY. Spoken overrides live in SAY below."""
import json, os, subprocess, sys, urllib.request, yaml
d, voice = sys.argv[1], sys.argv[2]
track = sys.argv[3] if len(sys.argv) > 3 else "voiceover"
SAY = {".md": " dot M D", "AppMap": "App Map", "appmap-fix": "app map fix"}
PAD = 0.45
HOLD = json.loads(os.environ.get("VO_HOLD", "{}"))  # scene id -> minimum ms (silence added after its last line)
key = os.environ["ELEVEN_API_KEY"]
p = os.path.join(d, "showcase.yaml")
doc = yaml.safe_load(open(p))
work = os.path.join(d, "voice"); os.makedirs(work, exist_ok=True)
parts = []
for s in doc["scenes"]:
    total = 0
    caps = s.get("captions", [])
    for i, c in enumerate(caps):
        text = c["text"]
        for a, b in SAY.items(): text = text.replace(a, b)
        raw = os.path.join(work, f"{s['id']}-{i}.mp3")
        tag = raw + ".txt"
        if not (os.path.exists(raw) and os.path.exists(tag) and open(tag).read() == text):
            body = json.dumps({"text": text, "model_id": "eleven_multilingual_v2",
                               "voice_settings": {"stability": 0.6, "similarity_boost": 0.75, "style": 0.0}}).encode()
            req = urllib.request.Request(f"https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=mp3_44100_128",
                                         data=body, headers={"xi-api-key": key, "Content-Type": "application/json"})
            open(raw, "wb").write(urllib.request.urlopen(req, timeout=120).read()); open(tag, "w").write(text)
            print("recorded", s["id"], i)
        wav = raw[:-4] + ".wav"
        pad = PAD
        if i == len(caps) - 1 and s["id"] in HOLD:
            spoken = sum(x.get("durationMs", 0) for x in caps[:i]) / 1000
            rawdur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", raw], capture_output=True, text=True).stdout)
            pad = max(PAD, HOLD[s["id"]] / 1000 - spoken - rawdur)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", f"apad=pad_dur={pad}", "-ar", "44100", "-ac", "1", wav], check=True)
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True).stdout)
        ms = int(round(dur * 1000 / 10) * 10)
        c["durationMs"] = ms; total += ms; parts.append(wav)
    if s.get("captions"):
        s["durationMs"] = total
lst = os.path.join(work, "list.txt")
open(lst, "w").write("".join(f"file '{os.path.abspath(x)}'\n" for x in parts))
out = os.path.join(d, "assets", f"{track}.mp3")
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "44100", "-b:a", "160k", out], check=True)
doc["meta"]["soundtrack"] = {"src": track, "sync": True}
yaml.safe_dump(doc, open(p, "w"), sort_keys=False, allow_unicode=True, width=1000)
print("track", out, "total s", sum(s.get("durationMs", 0) for s in doc["scenes"]) / 1000)
