import os, json, subprocess, datetime
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    ImageClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip
)
import numpy as np
from scipy.io import wavfile
from drive_upload import upload

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

ep_id = os.environ.get("EPISODE_ID") or "raat-ki-kahani-001"
script = (
    "Pooja ne purana phone on kiya. Battery forty-seven percent… "
    "charger laga hi nahi tha. Ek message: Main aa rahi hoon. "
    "Usne likha — Kaun? Reply aaya: Tumhare andar. "
    "Pooja ne khidki dekhi. Bahar koi nahi tha. "
    "Phir… uske reflection ne reply kiya."
)
caption = "Purana phone. 47% battery. Ek message jo reflection ne bheja."
description = "24-second Hinglish horror micro-story. Daily naya dar. Follow karo."
hashtags = "#horrorstories #hindihorror #hinglish #shorts #reels #raatkikahani"
title = "Aakhri Message"

vo_path = OUT / f"{ep_id}.mp3"
subprocess.run(
    [
        "edge-tts",
        "--voice", "hi-IN-SwaraNeural",
        "--rate=-8%",
        "--pitch=-2Hz",
        "--text", script,
        "--write-media", str(vo_path),
    ],
    check=True,
)

sr = 44100
vo_dur = AudioFileClip(str(vo_path)).duration
total = max(24.0, vo_dur + 2.0)
t = np.linspace(0, total, int(sr * total))
drone = (
    0.18 * np.sin(2 * np.pi * 55 * t)
    + 0.10 * np.sin(2 * np.pi * 58 * t)
    + 0.04 * np.random.randn(len(t))
)
drone *= (
    np.clip(np.linspace(0, 1, len(t)) * 8, 0, 1)
    * np.clip(np.linspace(1, 0, len(t)) * 6, 0, 1)
)
drone_path = OUT / "drone.wav"
wavfile.write(str(drone_path), sr, (drone * 32767).astype(np.int16))

W, H = 1080, 1920


def card(lines, dur):
    img = Image.new("RGB", (W, H), (6, 8, 12))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 62
        )
    except Exception:
        font = ImageFont.load_default()
    y = H // 2 - 100
    for ln in lines:
        d.text((90, y), ln, fill=(200, 220, 255), font=font)
        y += 90
    return ImageClip(np.array(img)).set_duration(dur)


shots = [
    card(["RAAT 12:00"], 2.5),
    card(["[ Pooja ]"], 4.0),
    card(["Battery 47%", "Main aa rahi hoon."], 5.0),
    card(["Pooja: Kaun?"], 4.0),
    card(["Tumhare andar."], 4.5),
    card(["[ khidki — bahar khali ]"], 4.0),
]
base_video = concatenate_videoclips(shots)
if base_video.duration < total:
    extra = card([" "], total - base_video.duration)
    video = concatenate_videoclips([base_video, extra])
else:
    video = base_video.subclip(0, total)
vo = AudioFileClip(str(vo_path)).set_start(1.0)
mus = AudioFileClip(str(drone_path)).volumex(0.35)
final = video.set_audio(CompositeAudioClip([vo, mus]))

mp4 = OUT / f"{ep_id}.mp4"
final.write_videofile(
    str(mp4), fps=30, codec="libx264", audio_codec="aac"
)

txt = OUT / f"{ep_id}.txt"
txt.write_text(
    f"Title: {title}\n"
    f"Caption: {caption}\n"
    f"Description: {description}\n"
    f"Hashtags: {hashtags}\n"
    f"Language: Hinglish\n"
    f"Duration: {int(total)} sec\n"
    f"Episode: {ep_id}\n"
    f"Instagram: MANUAL — upload MP4 to Reels, paste caption + hashtags\n",
    encoding="utf-8",
)

vid_id = upload(str(mp4), "video/mp4", f"{ep_id}.mp4")
txt_id = upload(str(txt), "text/plain", f"{ep_id}.txt")

entry = {
    "id": ep_id,
    "title": title,
    "generated_at": datetime.datetime.utcnow().isoformat() + "Z",
    "drive_video_id": vid_id,
    "drive_txt_id": txt_id,
    "caption": caption,
    "description": description,
    "hashtags": hashtags,
    "duration_sec": int(total),
    "status": "pending",
}
(OUT / "last_episode.json").write_text(json.dumps(entry, indent=2))
print("Generated + uploaded:", entry)
