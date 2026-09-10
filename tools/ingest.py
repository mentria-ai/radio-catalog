import argparse, json, os, re, subprocess, sys, hashlib

def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)

def probe(path):
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path])
    return json.loads(r.stdout or "{}")

def slug(s):
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:60] or "track"

def main():
    ap = argparse.ArgumentParser(description="Convert a folder of source tracks into an album for the catalog: opus audio, embedded art kept, credits carried.")
    ap.add_argument("src", help="folder with the downloaded audio files")
    ap.add_argument("--album", required=True, help="album id, e.g. ncs-electronic-01")
    ap.add_argument("--title", required=True, help="album display title")
    ap.add_argument("--artist", default="", help="album-level artist label if all tracks share one")
    ap.add_argument("--source", required=True, help="ncs | fma | cc | mentria")
    ap.add_argument("--license", required=True, help="license text or SPDX-like tag, e.g. 'CC BY 4.0' or 'NCS Usage Policy'")
    ap.add_argument("--credits", default="", help="JSON file mapping source filename -> {title, artist, url, credit}")
    ap.add_argument("--mood", default="upbeat", help="mood label the player uses for pacing")
    ap.add_argument("--energy", type=float, default=0.7)
    ap.add_argument("--art", default="", help="album cover image used for tracks that carry no embedded art")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    a = ap.parse_args()
    credits = json.load(open(a.credits)) if a.credits else {}
    tracks_dir = os.path.join(a.out, "tracks"); art_dir = os.path.join(a.out, "art"); os.makedirs(tracks_dir, exist_ok=True); os.makedirs(art_dir, exist_ok=True)
    album = {"id": a.album, "title": a.title, "artist": a.artist, "source": a.source, "license": a.license, "mood": a.mood, "energy": a.energy, "tracks": []}
    album_art = None
    if a.art and os.path.exists(a.art):
        out_cover = os.path.join(art_dir, a.album + ".jpg")
        r = run(["ffmpeg", "-y", "-i", a.art, "-vf", "scale=600:600:force_original_aspect_ratio=increase,crop=600:600", "-q:v", "3", out_cover])
        if r.returncode == 0: album_art = "art/" + a.album + ".jpg"
    album["art"] = album_art
    files = sorted(f for f in os.listdir(a.src) if f.lower().endswith((".mp3", ".wav", ".flac", ".m4a", ".ogg", ".opus")))
    if not files: sys.exit("no audio files in " + a.src)
    for f in files:
        src = os.path.join(a.src, f)
        info = probe(src); fmt = info.get("format", {}); tags = {k.lower(): v for k, v in (fmt.get("tags") or {}).items()}
        for st in info.get("streams", []):
            for k, v in (st.get("tags") or {}).items(): tags.setdefault(k.lower(), v)
        c = credits.get(f, {})
        title = c.get("title") or tags.get("title") or os.path.splitext(f)[0]
        artist = c.get("artist") or tags.get("artist") or a.artist
        tid = hashlib.sha1((a.album + "/" + f).encode()).hexdigest()[:8]
        base = "%s_%s" % (a.album, slug(title))
        if any(tr["file"] == base + ".opus" for tr in album["tracks"]): base += "-" + tid
        out_audio = os.path.join(tracks_dir, base + ".opus")
        r = run(["ffmpeg", "-y", "-i", src, "-vn", "-c:a", "libopus", "-b:a", "80k", "-map_metadata", "-1", out_audio])
        if r.returncode: sys.exit("ffmpeg failed on " + f + ": " + r.stderr[-300:])
        art = None
        has_pic = any(st.get("codec_type") == "video" for st in info.get("streams", []))
        if has_pic:
            out_art = os.path.join(art_dir, base + ".jpg")
            r = run(["ffmpeg", "-y", "-i", src, "-an", "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=600:600:force_original_aspect_ratio=increase,crop=600:600", "-q:v", "3", out_art])
            if r.returncode == 0: art = "art/" + base + ".jpg"
        dur = round(float(fmt.get("duration") or 0))
        album["tracks"].append({"id": tid, "file": os.path.basename(out_audio), "title": title, "artist": artist, "duration_sec": dur, "art": art or album_art, "url": c.get("url"), "credit": c.get("credit") or ("%s - %s" % (artist, title))})
        print("ok", f, "->", os.path.basename(out_audio), "art" if art else "no art", dur, "s")
    path = os.path.join(a.out, "albums", a.album + ".json")
    json.dump(album, open(path, "w"), indent=1)
    print("album written", path, len(album["tracks"]), "tracks")

main()
