"""Illustrate case 20 with the bundled footage and verified edit values, using FFmpeg."""
import argparse
from pathlib import Path
import os
import subprocess
import sys
import tempfile

SKILL = Path(__file__).resolve().parents[1] / "skills" / "jianying-local-edit"
sys.path.insert(0, str(SKILL / "scripts"))
import demo  # noqa: E402


def run(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-n", *args],
                   check=True, timeout=120)


def render(folder, label, color, output):
    # This is a preview for one fixed synthetic project, not a general draft renderer.
    info = demo.Draft(folder).info(0)
    video, audio, captions = (track["segments"] for track in info["tracks"])
    media = folder.parent / "media"
    picture = media / video[0]["value"]
    sound = media / audio[0]["value"]
    if picture.name not in demo.MEDIA or sound.name not in demo.MEDIA:
        raise ValueError("Expected the bundled example")
    font = (Path(os.environ["WINDIR"]) / "Fonts/msyhbd.ttc").as_posix().replace(":", r"\:")
    vf = [
        "drawbox=x=44:y=40:w=4:h=22:color=" + color + ":t=fill",
        f"drawtext=fontfile='{font}':text='{label}':fontcolor=white:fontsize=20:"
        "x=61:y=42:shadowcolor=black@0.6:shadowy=1",
        "drawbox=x=0:y=716:w=iw:h=4:color=white@0.15:t=fill",
        f"drawtext=fontfile='{font}':text=' ':fontsize=4:box=1:boxborderw=1:"
        f"boxcolor={color}:x=(w-4)*t/6:y=716",
    ]
    for i, seg in enumerate(captions):
        start, end = seg["seconds"]
        text_file = f"{label[:2]}-{i}.txt"
        Path(text_file).write_text(seg["value"], encoding="utf-8")
        vf.append(f"drawtext=fontfile='{font}':textfile='{text_file}':expansion=none:"
                  "fontcolor=white:fontsize=45:x=(w-tw)/2:y=591:shadowcolor=black@0.7:shadowy=2:"
                  f"enable='gte(t,{start})*lt(t,{end})'")
    a = audio[0]
    duration = a["seconds"][1] - a["seconds"][0]
    af = f"atrim=duration={duration},volume={a['volume']},apad=whole_dur=6"
    run("-i", picture, "-i", sound, "-map", "0:v", "-map", "1:a", "-vf", ",".join(vf),
        "-af", af, "-t", "6", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-crf", "17",
        "-c:a", "pcm_s16le", "-map_metadata", "-1", output)


def build(dest):
    dest.mkdir(parents=True, exist_ok=False)
    prev = Path.cwd()
    with tempfile.TemporaryDirectory() as tmp:
        try:
            os.chdir(tmp)
            work = Path(tmp).resolve() / "lesson"
            result = demo.preview(work, demo.cases()["20"])
            render(work / "copy", "01    BEFORE", "0x7BE6FB", "a.mkv")
            demo.publish(work, result["review"])
            render(work / "copy", "02    AFTER", "0xFFD795", "b.mkv")
            demo.publish(work, result["review"], restore=True)
            Path("parts.txt").write_text("file 'a.mkv'\nfile 'b.mkv'\n", encoding="ascii")
            run("-f", "concat", "-safe", "1", "-i", "parts.txt", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", dest / "case-20.mp4")
            run("-ss", "1.133", "-i", "a.mkv", "-ss", "1.133", "-i", "b.mkv",
                "-filter_complex", "[0:v][1:v]hstack,scale=1680:-2", "-frames:v", "1",
                "-q:v", "2", "-update", "1", dest / "compare.jpg")
        finally:
            os.chdir(prev)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    build(parser.parse_args().out.resolve())
