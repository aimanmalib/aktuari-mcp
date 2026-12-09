"""Build the demo video from the recorded casts in demo/scenes/, the scenes in demo/video.json and the
narration lines in demo/narration.json.

    python3 demo/video.py stage DIR [--voice VOICE_DIR]   # GIFs (agg), cards, subtitles, fonts, voice and render.sh into DIR
    sh render.sh                         # inside DIR, on a machine with ffmpeg; writes $KELUAR/video.mp4 (or ./out/)
    python3 demo/video.py publish MP4 DEST_PREFIX   # checks the length, measures loudness, writes DEST_PREFIX.mp4/.srt/.json

VOICE_DIR holds one audio file per narration line (<line id>.mp3, e.g. from `vp suara`, in work/suara/). Each line starts
at its scene's start plus voice.lead_in, the next one voice.gap after it; the mix is loudness-normalised (voice.loudnorm).
Without --voice the video is silent and the subtitles split each scene's time evenly.

Record the scenes first (real runs, no edits): asciinema rec -c "python3 demo/show.py <scene>" demo/scenes/<scene>.cast
"""
import hashlib
import json
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
CONFIG = Path(__file__).resolve().parent / "video.json"


def load(path=CONFIG):
    cfg = json.loads(Path(path).read_text(encoding="utf-8"))
    if cfg.get("narration"):
        lines = json.loads((REPO / cfg["narration"]).read_text(encoding="utf-8"))["baris"]
        cfg["narration_text"] = {b["id"]: b["sari"] for b in lines}
    return cfg


def wrap(text, width=64):
    """Split a caption into at most two lines, at the space nearest the middle."""
    if len(text) <= width:
        return text
    mid = len(text) // 2
    cut = min((i for i, ch in enumerate(text) if ch == " "), key=lambda i: abs(i - mid))
    return text[:cut] + "\n" + text[cut + 1:]


def captions(cfg, scene):
    return [cfg["narration_text"][i] for i in scene.get("lines", [])] or scene.get("caption") or []


def voice_plan(cfg, durations):
    """[(line id, start s, length s)] with each scene's lines one after another; refuses a scene its voice overruns."""
    v, plan, start = cfg["voice"], [], 0.0
    for scene in cfg["scenes"]:
        t = start + v["lead_in"]
        for lid in scene.get("lines", []):
            plan.append((lid, round(t, 3), durations[lid]))
            t += durations[lid] + v["gap"]
        if t - v["gap"] > start + scene["seconds"]:
            raise ValueError(f"scene {scene['id']}: voice runs {t - v['gap'] - start:.1f} s, scene is {scene['seconds']} s")
        start += scene["seconds"]
    return plan


def total_seconds(cfg):
    return sum(s["seconds"] for s in cfg["scenes"])


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(cfg, durations=None):
    """One cue per narration line: timed to the voice when durations are known, else a scene's lines share its time."""
    timed = iter(voice_plan(cfg, durations)) if durations else None
    cues, start = [], 0.0
    for scene in cfg["scenes"]:
        lines = captions(cfg, scene)
        step = scene["seconds"] / max(len(lines), 1)
        for i, line in enumerate(lines):
            if timed:
                _, a, n = next(timed)
                b = a + n
            else:
                a, b = start + i * step, start + (i + 1) * step - 0.1
            cues.append(f"{len(cues) + 1}\n{stamp(a)} --> {stamp(b)}\n{wrap(line)}\n")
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


def voice_mix(cfg, plan):
    """ffmpeg command: every line at its start time, mixed, padded to the video length and loudness-normalised."""
    v, total = cfg["voice"], total_seconds(cfg)
    ins = " ".join(f"-i voice/{lid}.mp3" for lid, _, _ in plan)
    parts = [f"[{k}:a]aresample={v['sample_rate']},adelay={round(t * 1000)}:all=1[a{k}]" for k, (_, t, _) in enumerate(plan)]
    mix = "".join(f"[a{k}]" for k in range(len(plan)))
    parts.append(f"{mix}amix=inputs={len(plan)}:normalize=0,apad=whole_dur={total},loudnorm={v['loudnorm']},"
                 f"aresample={v['sample_rate']}[out]")
    return (f"ffmpeg -v error -y {ins} -filter_complex {shlex.quote(';'.join(parts))} -map '[out]' -t {total} "
            f"-ac 2 voice.wav")


def render_script(cfg, plan=None):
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
    if plan:
        out.append(voice_mix(cfg, plan))
        audio = "-i voice.wav -map 0:v -map 1:a -c:a aac -b:a 160k"
    else:
        audio = "-f lavfi -i anullsrc=r=48000:cl=stereo -c:a aac -b:a 64k"
    out.append(f"ffmpeg -v error -y -f concat -safe 0 -i list.txt {audio} "
               f"-vf {sub} {enc} -shortest -movflags +faststart \"$OUT/video.mp4\"")
    out.append('cp video.srt "$OUT/video.srt"')
    return "\n".join(out) + "\n"


def stage(dest, cfg=None, agg="agg", voice=None):
    cfg = cfg or load()
    dest = Path(dest)
    plan = None
    if voice:
        (dest / "voice").mkdir(parents=True, exist_ok=True)
        ids = [lid for s in cfg["scenes"] for lid in s.get("lines", [])]
        for lid in ids:
            shutil.copy(Path(voice) / f"{lid}.mp3", dest / "voice")
        plan = voice_plan(cfg, {lid: duration(dest / "voice" / f"{lid}.mp3") for lid in ids})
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
    (dest / "video.srt").write_text(srt(cfg, plan and {lid: n for lid, _, n in plan}), encoding="utf-8")
    (dest / "render.sh").write_text(render_script(cfg, plan), encoding="utf-8")
    return dest


def duration(mp4, ffprobe="ffprobe"):
    out = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp4)],
                         check=True, capture_output=True, text=True).stdout
    return float(out.strip())


def loudness(mp4, ffmpeg="ffmpeg"):
    """Integrated loudness (LUFS) and true peak (dBTP) of the file's audio, from ffmpeg's ebur128 summary."""
    err = subprocess.run([ffmpeg, "-nostats", "-hide_banner", "-i", str(mp4), "-vn", "-af", "ebur128=peak=true",
                          "-f", "null", "-"], check=True, capture_output=True, text=True).stderr
    summary = err[err.rindex("Summary:"):]
    return (float(re.search(r"I:\s+(-?[\d.]+) LUFS", summary)[1]), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", summary)[1]))


def x_length(text):
    """Length as X counts it: every link (or the VIDEO_URL placeholder) is 23."""
    return len(re.sub(r"https?://\S+|VIDEO_URL", "x" * 23, text))


def publish(mp4, prefix, cfg=None, subtitles=None):
    cfg = cfg or load()
    d = duration(mp4)
    if not cfg.get("min_seconds", 60) <= d <= cfg.get("max_seconds", 90):
        sys.exit(f"video is {d:.1f} s; it must be {cfg.get('min_seconds', 60)}-{cfg.get('max_seconds', 90)} s")
    if x_length(cfg["x_reply"]) > 280:
        sys.exit("x_reply is longer than 280")
    shutil.copy(mp4, f"{prefix}.mp4")
    staged = Path(subtitles or Path(mp4).with_suffix(".srt"))
    Path(f"{prefix}.srt").write_text(staged.read_text(encoding="utf-8") if staged.exists() else srt(cfg), encoding="utf-8")
    lufs, dbtp = loudness(mp4)
    meta = {"seconds": round(d, 1), "sha256": hashlib.sha256(Path(mp4).read_bytes()).hexdigest(), "lufs": lufs,
            "dbtp": dbtp, "subtitles": Path(f"{prefix}.srt").name, "youtube": cfg["youtube"], "x_reply": cfg["x_reply"]}
    Path(f"{prefix}.json").write_text(json.dumps(meta, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{prefix}.mp4 {d:.1f} s {lufs} LUFS {dbtp} dBTP")


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "stage":
        print(stage(sys.argv[2], voice=sys.argv[4] if sys.argv[3:4] == ["--voice"] else None))
    elif len(sys.argv) >= 4 and sys.argv[1] == "publish":
        publish(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
