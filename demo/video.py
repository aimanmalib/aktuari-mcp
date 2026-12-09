"""Build the 60-90 s demo video from the recorded casts in demo/scenes/ and the text in demo/video.json.

    python3 demo/video.py stage DIR      # GIFs (agg), cards, subtitles, fonts and render.sh into DIR
    sh render.sh                         # inside DIR, on a machine with ffmpeg; writes $KELUAR/video.mp4 (or ./out/)
    python3 demo/video.py publish MP4 DEST_PREFIX   # checks the length, writes DEST_PREFIX.mp4/.srt/.json

Record the scenes first (real runs, no edits): asciinema rec -c "python3 demo/show.py <scene>" demo/scenes/<scene>.cast
"""
import json
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = Path(__file__).resolve().parent / "video.json"


def load(path=CONFIG):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def total_seconds(cfg):
    return sum(s["seconds"] for s in cfg["scenes"])


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(cfg):
    """One cue per caption line; a scene's lines share its time evenly."""
    cues, start = [], 0.0
    for scene in cfg["scenes"]:
        lines = scene.get("caption") or []
        step = scene["seconds"] / max(len(lines), 1)
        for i, line in enumerate(lines):
            a, b = start + i * step, start + (i + 1) * step - 0.1
            cues.append(f"{len(cues) + 1}\n{stamp(a)} --> {stamp(b)}\n{line}\n")
        start += scene["seconds"]
    return "\n".join(cues)


def _drawtext(cfg, textfile, font, size, colour, x, y):
    return (f"drawtext=fontfile=fonts/{cfg['fonts'][font]}:textfile={textfile}:fontsize={size}"
            f":fontcolor={cfg['colours'][colour]}:x={x}:y={y}")


def segment_filter(cfg, i, scene):
    """ffmpeg -vf chain for one scene; text is read from files written by stage()."""
    w, h = cfg["size"]
    if "card" in scene:
        return ",".join(_drawtext(cfg, f"t{i}_{j}.txt", c["font"], c["size"], c["colour"], "(w-text_w)/2", c["y"])
                        for j, c in enumerate(scene["card"]))
    lab = cfg["label"]
    k = cfg["cast_crop"]  # agg leaves stray edge pixels; trim them
    return (f"crop=iw-{2 * k}:ih-{2 * k},tpad=stop_mode=clone:stop_duration={scene['seconds']},"
            f"pad={w}:{h}:(ow-iw)/2:{cfg['cast_top']}:color={cfg['colours']['background']},fps={cfg['fps']},"
            + _drawtext(cfg, f"t{i}_label.txt", "mono", lab["size"], "accent", lab["x"], lab["y"]))


def render_script(cfg):
    w, h = cfg["size"]
    bg, fps, crf = cfg["colours"]["background"], cfg["fps"], cfg["crf"]
    enc = f"-c:v libx264 -preset medium -crf {crf} -pix_fmt yuv420p -r {fps}"
    out = ["#!/bin/sh", "set -eu", 'OUT="${KELUAR:-./out}"', 'mkdir -p "$OUT"', ": > list.txt"]
    for i, s in enumerate(cfg["scenes"]):
        vf = shlex.quote(segment_filter(cfg, i, s))
        src = (f"-f lavfi -i color=c={bg}:s={w}x{h}:r={fps}:d={s['seconds']}" if "card" in s else f"-i {s['id']}.gif")
        out.append(f"ffmpeg -v error -y {src} -vf {vf} -t {s['seconds']} {enc} seg{i}.mp4")
        out.append(f"echo \"file 'seg{i}.mp4'\" >> list.txt")
    style = cfg["subtitle_style"].format(family=cfg["fonts"]["subtitle_family"])
    sub = shlex.quote(f"subtitles=video.srt:fontsdir=fonts:force_style='{style}'")
    out.append(f"ffmpeg -v error -y -f concat -safe 0 -i list.txt -f lavfi -i anullsrc=r=48000:cl=stereo "
               f"-vf {sub} {enc} -c:a aac -b:a 64k -shortest -movflags +faststart \"$OUT/video.mp4\"")
    out.append('cp video.srt "$OUT/video.srt"')
    return "\n".join(out) + "\n"


def stage(dest, cfg=None, agg="agg"):
    cfg = cfg or load()
    dest = Path(dest)
    (dest / "fonts").mkdir(parents=True, exist_ok=True)
    for key in ("regular", "bold", "mono"):
        shutil.copy(Path(cfg["fonts"]["source_dir"]) / cfg["fonts"][key], dest / "fonts")
    a = cfg["agg"]
    for i, s in enumerate(cfg["scenes"]):
        if "card" in s:
            for j, c in enumerate(s["card"]):
                (dest / f"t{i}_{j}.txt").write_text(c["text"], encoding="utf-8")
            continue
        (dest / f"t{i}_label.txt").write_text(s["label"], encoding="utf-8")
        subprocess.run([agg, "--cols", str(a["cols"]), "--rows", str(a["rows"]), "--font-size", str(a["font_size"]),
                        "--theme", a["theme"], "--last-frame-duration", str(a["last_frame_seconds"]),
                        str(REPO / s["cast"]), str(dest / f"{s['id']}.gif")], check=True, capture_output=True)
    (dest / "video.srt").write_text(srt(cfg), encoding="utf-8")
    (dest / "render.sh").write_text(render_script(cfg), encoding="utf-8")
    return dest


def duration(mp4, ffprobe="ffprobe"):
    out = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def publish(mp4, prefix, cfg=None):
    cfg = cfg or load()
    d = duration(mp4)
    if not 60 <= d <= 90:
        sys.exit(f"video is {d:.1f} s; it must be 60-90 s")
    shutil.copy(mp4, f"{prefix}.mp4")
    Path(f"{prefix}.srt").write_text(srt(cfg), encoding="utf-8")
    meta = dict(cfg["youtube"], duration_seconds=round(d, 1), subtitles=Path(f"{prefix}.srt").name)
    Path(f"{prefix}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{prefix}.mp4 {d:.1f} s")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "stage":
        print(stage(sys.argv[2]))
    elif len(sys.argv) >= 4 and sys.argv[1] == "publish":
        publish(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
