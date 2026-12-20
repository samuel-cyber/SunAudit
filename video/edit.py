"""Cut, zoom, crossfade, caption and mix the SunAudit demo video with ffmpeg.
Inputs: video/out/raw/*.webm, raw/marks.json, durations.json, vo/vo*.mp3.
Outputs: video/out/sunaudit-demo.mp4, sunaudit-demo-square.mp4, thumbnail.png."""
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
OUT = Path(__file__).resolve().parent / "out"
RAW = OUT / "raw"
M = json.loads((RAW / "marks.json").read_text())
D = json.loads((OUT / "durations.json").read_text())
XF = 0.4      # crossfade seconds
LEAD = 0.35   # voice starts this long into each scene

# file, start in the raw recording, length, push-in zoom
S4_START = M["lightsout"] - 12.5
CLIPS = [
    ("s1", M["s1"], D["s1"], False),
    ("s2", M["s2"], D["s2"], False),
    ("app", M["s3"], D["s3"], False),
    ("app", S4_START, D["s4"], True),
    ("app", M["s5"], D["s5"], False),
    ("app", M["s6"], D["s6"], False),
    ("app", M["s7"], D["s7"], True),
    ("s8", M["s8"], D["s8"], False),
]
VO = [
    "This week, Nigeria's grid collapsed twice in one day. | Everyone is buying solar, mostly off a WhatsApp quote.",
    "Like this one. ₦3.1 million, promising 24/7 light. | The vendor wants a deposit by tomorrow. | Will it even last the night?",
    "SunAudit. | A solar quote is a promise. SunAudit tests the engineering behind it.",
    "Paste the quote. Gemini reads every spec, along with the exact words it came from. | Then a physics engine, not AI, simulates your night in 15-minute steps. | At 4:22 a.m., the power dies. | And the panels are wired to 198 volts, on an inverter rated for 145.",
    "Every finding shows its working: what the vendor said, the calculation, | what the equipment allows, and why it matters.",
    "Vague quote? SunAudit turns missing specs into a range, | and ranks the questions to ask your vendor. | Paste their reply, and it re-runs.",
    "Find the fix gives the smallest change that works | in December and in the rainy season. | Then send the questions on WhatsApp, before you pay a kobo.",
    "SunAudit. Know before you pay.",
]

starts, t = [], 0.0
for _, _, dur, _ in CLIPS:
    starts.append(t)
    t += dur - XF
TOTAL = t + XF


def ts(x):
    h, r = divmod(x, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def ass(width, height, fontsize, margin_v, wm_size):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,{fontsize},&H00FFFFFF,&H00FFFFFF,&H64000000,&H96000000,0,0,0,0,100,100,0,0,1,1.6,2.5,2,{int(width*0.1)},{int(width*0.1)},{margin_v},1
Style: Wm,DejaVu Sans,{wm_size},&H40FFFFFF,&H40FFFFFF,&H80000000,&H80000000,1,0,0,0,100,100,0,0,1,0,1.5,9,40,40,34,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    for i, line in enumerate(VO):
        parts = [p.strip() for p in line.split("|")]
        vo_len = D["vo"][i]
        total_chars = sum(len(p) for p in parts)
        t0 = starts[i] + LEAD
        for p in parts:
            dt = vo_len * len(p) / total_chars
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(t0 + dt - 0.05)},Cap,,0,0,0,,{p}")
            t0 += dt
    ev.append(f"Dialogue: 0,{ts(starts[2] + 0.5)},{ts(starts[7] + 0.2)},Wm,,0,0,0,,{{\\fad(400,300)}}SunAudit")
    return head + "\n".join(ev) + "\n"


def run(args):
    print(" ".join(str(a) for a in args[-1:]))
    subprocess.run([FF, "-y", "-v", "error", "-stats", *map(str, args)], check=True)


def picture():
    """Cut + zoom + crossfade into one silent 1920x1080 30 fps video."""
    inputs, chains = [], []
    for i, (name, start, dur, zoom) in enumerate(CLIPS):
        inputs += ["-ss", f"{start:.3f}", "-t", f"{dur + 0.1:.3f}", "-i", RAW / f"{name}.webm"]
        f = f"[{i}:v]fps=30,scale=1920:1080,setsar=1,trim=duration={dur:.3f},setpts=PTS-STARTPTS"
        if zoom:
            frames = int(dur * 30)
            f += (f",scale=2880:1620:flags=bicubic,zoompan=z='1+0.08*on/{frames}':x='iw/2-iw/zoom/2':"
                  f"y='ih/2-ih/zoom/2':d=1:s=1920x1080:fps=30")
        chains.append(f + ",format=yuv420p" + f"[v{i}]")
    prev = "v0"
    for i in range(1, len(CLIPS)):
        off = starts[i]
        chains.append(f"[{prev}][v{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[x{i}]")
        prev = f"x{i}"
    run([*inputs, "-filter_complex", ";".join(chains), "-map", f"[{prev}]", "-c:v", "libx264", "-preset", "veryfast",
         "-crf", "16", "-pix_fmt", "yuv420p", "-r", "30", OUT / "picture.mp4"])


def voice():
    inputs, chains, labels = [], [], []
    for i in range(len(VO)):
        inputs += ["-i", OUT / "vo" / f"vo{i + 1}.mp3"]
        ms = int((starts[i] + LEAD) * 1000)
        chains.append(f"[{i}:a]aresample=48000,adelay={ms}|{ms}[a{i}]")
        labels.append(f"[a{i}]")
    chains.append("".join(labels) + f"amix=inputs={len(VO)}:normalize=0,apad,atrim=duration={TOTAL:.3f},"
                  "loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
    run([*inputs, "-filter_complex", ";".join(chains), "-map", "[a]", "-c:a", "pcm_s16le", OUT / "voice.wav"])


def final():
    (OUT / "captions.ass").write_text(ass(1920, 1080, 46, 64, 30))
    (OUT / "captions-square.ass").write_text(ass(1080, 1080, 40, 70, 28))
    common = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
              "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-shortest"]
    run(["-i", OUT / "picture.mp4", "-i", OUT / "voice.wav", "-vf", f"ass={OUT / 'captions.ass'}", *common,
         OUT / "sunaudit-demo.mp4"])
    run(["-i", OUT / "picture.mp4", "-i", OUT / "voice.wav",
         "-vf", f"crop=1104:1080:408:0,pad=1104:1104:0:12:color=0x050914,scale=1080:1080,ass={OUT / 'captions-square.ass'}", *common, OUT / "sunaudit-demo-square.mp4"])
    thumb_t = starts[3] + (M["lightsout"] - S4_START) + 3.0
    run(["-ss", f"{thumb_t:.2f}", "-i", OUT / "picture.mp4", "-frames:v", "1", "-vf", "scale=1280:720", OUT / "thumbnail.png"])


if __name__ == "__main__":
    print("total", round(TOTAL, 2), "starts", [round(s, 2) for s in starts])
    picture()
    voice()
    final()
