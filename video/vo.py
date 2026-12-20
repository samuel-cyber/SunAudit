"""Generate one voiceover file per scene with edge-tts and print each length."""
import asyncio, subprocess, sys
import edge_tts, imageio_ffmpeg

LINES = [
    "This week, Nigeria's grid collapsed twice in one day. Everyone is buying solar, mostly off a WhatsApp quote.",
    "Like this one. Three point one million naira, promising twenty-four seven light. The vendor wants a deposit by tomorrow. Will it even last the night?",
    "SunAudit. A solar quote is a promise. SunAudit tests the engineering behind it.",
    "Paste the quote. Gemini reads every spec, along with the exact words it came from. Then a physics engine, not AI, simulates your night in fifteen-minute steps. At four twenty-two a.m., the power dies. And the panels are wired to a hundred and ninety-eight volts, on an inverter rated for one forty-five.",
    "Every finding shows its working: what the vendor said, the calculation, what the equipment allows, and why it matters.",
    "Vague quote? SunAudit turns missing specs into a range, and ranks the questions to ask your vendor. Paste their reply, and it re-runs.",
    "Find the fix gives the smallest change that works in December and in the rainy season. Then send the questions on WhatsApp, before you pay a kobo.",
    "SunAudit. Know before you pay.",
]
VOICES = ["en-NG-AbeoNeural", "en-NG-EzinneNeural", "en-GB-RyanNeural"]
FF = imageio_ffmpeg.get_ffmpeg_exe()


async def main(out):
    for voice in VOICES:
        try:
            for i, text in enumerate(LINES, 1):
                await edge_tts.Communicate(text, voice, rate="+0%").save(f"{out}/vo{i}.mp3")
            print("voice", voice)
            break
        except Exception as e:
            print("voice failed", voice, e)
    for i in range(1, len(LINES) + 1):
        r = subprocess.run([FF, "-i", f"{out}/vo{i}.mp3"], capture_output=True, text=True)
        dur = [l for l in r.stderr.splitlines() if "Duration" in l][0].split(",")[0].split()[-1]
        print(i, dur)

asyncio.run(main(sys.argv[1]))
