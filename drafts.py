"""Pair videos with SRT files and build separate editable Jianying drafts."""
import argparse
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import uuid
import time

import pyJianYingDraft as jy


def timestamp(value):
    match = re.fullmatch(r"(\d{1,5}):([0-5]\d):([0-5]\d)[,.](\d{1,3})", value)
    if not match:
        raise ValueError(f"时间格式错误 / Invalid timestamp: {value}")
    h, m, s, fraction = match.groups()
    return ((int(h) * 3600 + int(m) * 60 + int(s)) * 1000 + int(fraction.ljust(3, "0"))) * 1000


def captions(raw, duration):
    result = []
    for number, block in enumerate(re.split(r"\n[ \t]*\n+", raw.strip()), 1):
        lines = block.strip().splitlines()
        if lines and lines[0].strip().isdigit():
            lines.pop(0)
        parts = re.split(r"\s*-->\s*", lines.pop(0).strip()) if lines else []
        if len(parts) != 2 or not lines or any("-->" in line for line in lines):
            raise ValueError(f"字幕块格式错误 / Invalid cue #{number}")
        start, end = map(timestamp, parts)
        if start >= end or end > duration:
            raise ValueError(f"字幕时长异常或越界 / Out of range #{number}")
        if result and start < result[-1][1]:
            raise ValueError(f"字幕重叠或乱序 / Overlap or unsorted #{number}")
        result.append((start, end, "\n".join(lines).strip()))
    return result


def pairs(folder):
    groups = {}
    for file in sorted(folder.iterdir()):
        ext = file.suffix.lower()
        if not file.is_file() or ext not in {".mp4", ".mov", ".mkv", ".srt"}:
            continue
        group = groups.setdefault(file.stem.casefold(), [[], []])
        group[int(ext == ".srt")].append(file)
    for videos, subs in groups.values():
        if len(videos) != 1 or len(subs) != 1:
            raise ValueError(f"每组需要一个视频和一个 SRT / Pair mismatch: {(videos or subs)[0].stem}")
        yield videos[0], subs[0]


def prepare(folder, output):
    jobs = []
    for video, subtitle in pairs(folder):
        name = "JY-" + video.stem
        if os.path.lexists(output / name):
            raise FileExistsError(f"已存在 / Already exists: {name}")
        try:
            media = jy.VideoMaterial(str(video.resolve()))
            rows = captions(subtitle.read_text(encoding="utf-8-sig"), media.duration)
        except Exception as exc:
            raise ValueError(f"{video.name} + {subtitle.name}: {exc}") from exc
        jobs.append((name, media, rows))
    if not jobs:
        raise ValueError("找不到视频和字幕 / No video and SRT pairs")
    return jobs


def create(folder, job, size, position, staging, output):
    name, media, rows = job
    script = folder.create_draft(name, media.width, media.height, fps=30, allow_replace=False)
    video = script.append_track(jy.TrackSpec(jy.TrackType.video, "Video"))
    text = script.append_track(jy.TrackSpec(jy.TrackType.text, "Captions"))
    script.add_segment(jy.VideoSegment(media, jy.Timerange(0, media.duration)), video)
    for start, end, body in rows:
        segment = jy.TextSegment(body, jy.Timerange(start, end - start),
                                 style=jy.TextStyle(size=size, align=1, auto_wrapping=True),
                                 border=jy.TextBorder(width=25),
                                 clip_settings=jy.ClipSettings(transform_y=position))
        script.add_segment(segment, text)
    script.save()
    # The library ships static template IDs. Give each draft its own identity.
    base = staging / name
    uid = str(uuid.uuid4()).upper()
    now = time.time_ns() // 1000
    for filename, fields in [
        ("draft_content.json", dict(id=uid)),
        ("draft_meta_info.json", dict(draft_id=uid, draft_name=name,
             draft_fold_path=(output / name).as_posix(), draft_root_path=output.as_posix(),
             tm_duration=media.duration, tm_draft_create=now, tm_draft_modified=now)),
    ]:
        path = base / filename
        data = json.loads(path.read_text(encoding="utf-8"))
        data.update(fields)
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    folder.load_template(name)


def batch(source, output, size=8, position=-0.7, check=False):
    source, output = Path(source).resolve(), Path(output).resolve()
    if not source.is_dir() or not output.is_dir() or source == output:
        raise ValueError("请选择两个不同的现有目录 / Choose two different existing folders")
    if not 1 <= size <= 40 or not -1 <= position <= 1:
        raise ValueError("Size 1–40, Y -1 to 1")
    jobs = prepare(source, output)
    summary = [f"{name}   {m.width}×{m.height}   {len(rows)} cues" for name, m, rows in jobs]
    if check:
        return summary
    # Stage outside the destination names. Only publish drafts that reload.
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        folder = jy.DraftFolder(tmp)
        for job in jobs:
            create(folder, job, size, position, Path(tmp), output)
        for name, _, _ in jobs:
            dest = output / name
            dest.mkdir(exist_ok=False)
            for entry in (Path(tmp) / name).iterdir():
                entry.rename(dest / entry.name)
            jy.DraftFolder(str(output)).load_template(name)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--check", action="store_true", help="Preflight only")
    parser.add_argument("--size", type=float, default=8)
    parser.add_argument("--y", type=float, default=-0.7)
    args = parser.parse_args()
    try:
        print("\n".join(batch(args.source, args.output, args.size, args.y, args.check)))
    except Exception as error:
        sys.exit(str(error))
