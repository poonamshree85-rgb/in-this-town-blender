#!/usr/bin/env python3
import asyncio
import json
import os
import subprocess
from pathlib import Path
import edge_tts

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_PATH = ROOT / "story" / "script.json"
BUILD = ROOT / "build"
BUILD.mkdir(parents=True, exist_ok=True)


async def synth_beat(text: str, voice: str, rate: str, out_mp3: Path, out_vtt: Path):
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()
    with open(out_mp3, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                submaker.feed(chunk)
    out_vtt.write_text(submaker.get_srt(), encoding="utf-8")


def mp3_duration(path: Path) -> float:
    out = subprocess.check_output(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


async def main():
    data = json.loads(SCRIPT_PATH.read_text(encoding="utf-8"))
    voice = data.get("voice", "en-US-AndrewNeural")
    rate = data.get("rate", "+8%")
    beats_dir = BUILD / "beats_audio"
    beats_dir.mkdir(parents=True, exist_ok=True)

    concat_list = []
    timeline = []
    t = 0.0

    for beat in data["beats"]:
        bid = beat["id"]
        mp3 = beats_dir / f"beat_{bid:02d}.mp3"
        srt = beats_dir / f"beat_{bid:02d}.srt"
        await synth_beat(beat["text"], voice, rate, mp3, srt)
        dur = mp3_duration(mp3)
        timeline.append({
            **beat,
            "start": round(t, 3),
            "end": round(t + dur, 3),
            "duration": round(dur, 3),
        })
        concat_list.append(f"file '{mp3.resolve()}'")
        t += dur

    list_file = BUILD / "concat_audio.txt"
    list_file.write_text("\n".join(concat_list), encoding="utf-8")
    voice_out = BUILD / "voice.mp3"
    subprocess.check_call([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0",
        "-i", str(list_file), "-c", "copy", str(voice_out)
    ])

    meta = {
        "title": data["title"],
        "fps": data["fps"],
        "width": data["width"],
        "height": data["height"],
        "total_duration": round(t, 3),
        "total_frames": int(round(t * data["fps"])),
        "beats": timeline,
    }
    (BUILD / "timings.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"Prepared audio: {t:.2f}s ({meta['total_frames']} frames) across {len(timeline)} beats.")


if __name__ == "__main__":
    asyncio.run(main())
