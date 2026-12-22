"""The game's speech as .wav files, and its transcript (many lines are spoken without any text on screen).

    python -X utf8 tools/voices.py export            # work/voice/eve/<file>_<nn>.wav, one per voice of an event file
                                                     # (nn counts the voices), work/voice/str/<movie>.wav
    work/voice/venv/Scripts/python -X utf8 tools/voices.py transcribe OUT.tsv WAV.. [--words] [--prompt TEXT]
    python -X utf8 tools/voices.py list [FILE ..]    # voices beside the script: which text each one follows

The venv (not in git): uv venv --python 3.12 work/voice/venv, then uv pip install --python work/voice/venv/Scripts/python.exe
faster-whisper nvidia-cublas-cu12 nvidia-cudnn-cu12 numpy
Transcript rows: file, start s, end s, no-speech probability, average log probability, text.
"""
import argparse
import glob
import os
import site
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
OUT = ROOT / "work/voice"
RATE = 22050                    # samples per second of the event voices
VOICE, FACE, MUSIC, TEXT = 0, 1, 2, 3


def vag(data, rate):
    """SPU ADPCM behind the header ffmpeg wants."""
    return b"VAGp" + struct.pack(">III", 0x20, 0, len(data)) + struct.pack(">I", rate) + b"\0" * 28 + data


def ffmpeg(source, target, given=None, *options):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *options, "-i", source, "-ac", "1", str(target)], input=given, check=True)


def voices(name):
    """[(number of voice, number of texts before it, True if a text belongs to it, ADPCM)] of EVE/<name>.EVE."""
    from formats import TREE, eve_parse
    out, texts, fresh = [], 0, False
    for kind, _, data, _ in eve_parse((TREE / f"EVE/{name}.EVE").read_bytes()):
        if kind == TEXT:
            texts, fresh = texts + 1, True
        elif kind == VOICE:
            out.append((len(out) + 1, texts, fresh, data))
            fresh = False
    return out


def names():
    from formats import TREE
    return sorted(p.stem for p in (TREE / "EVE").glob("*.EVE"))


def export():
    from concurrent.futures import ThreadPoolExecutor
    from formats import TREE
    (OUT / "eve").mkdir(parents=True, exist_ok=True)
    (OUT / "str").mkdir(exist_ok=True)
    jobs = [(f"{n}_{i:02d}", data) for n in names() for i, _, _, data in voices(n)]
    jobs = [j for j in jobs if not (OUT / f"eve/{j[0]}.wav").exists()]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda j: ffmpeg("-", OUT / f"eve/{j[0]}.wav", vag(j[1], RATE), "-f", "vag"), jobs))
        movies = list(pool.map(movie, sorted((TREE / "STR").glob("*.STR"))))
    print(f"{len(jobs)} new voices, {len(movies)} movies")


def movie(path):
    """work/voice/str/<movie>.str with whole raw sectors, as ffmpeg reads them (picture and sound), and its .wav"""
    from skill import SKILL
    sys.path.append(str(Path(SKILL) / "scripts"))
    from str2352 import convert
    raw = OUT / f"str/{path.stem}.str"
    raw.write_bytes(convert(path.read_bytes()))
    ffmpeg(str(raw), OUT / f"str/{path.stem}.wav", None, "-f", "psxstr")


def pcm(path):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32)


def transcribe(out, wavs, words, prompt):
    """Clips up to 29 s go through the model 12 at a time (1874 voices in minutes); longer files one by one."""
    from bisect import bisect_right
    from concurrent.futures import ThreadPoolExecutor
    import numpy as np
    for sp in site.getsitepackages():                 # CUDA DLLs from the nvidia wheels
        for d in glob.glob(os.path.join(sp, "nvidia", "*", "bin")):
            os.add_dll_directory(d)
            os.environ["PATH"] = d + os.pathsep + os.environ["PATH"]
    from faster_whisper import BatchedInferencePipeline, WhisperModel
    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")
    batched = BatchedInferencePipeline(model=model)
    rows = ["file\tstart\tend\tno_speech\tlogprob\ttext"]

    def add(name, s, start):
        if words:
            rows.extend(f"{name}\t{w.start - start:.2f}\t{w.end - start:.2f}\t\t{w.probability:.2f}\t{w.word}" for w in s.words)
        else:
            rows.append(f"{name}\t{s.start - start:.2f}\t{s.end - start:.2f}\t{s.no_speech_prob:.2f}\t{s.avg_logprob:.2f}"
                        f"\t{s.text.strip()}")

    paths = [Path(p) for w in wavs for p in (sorted(glob.glob(w)) or [w])]
    with ThreadPoolExecutor(8) as pool:
        sounds = list(zip(paths, pool.map(pcm, paths)))
    short = [(p, a) for p, a in sounds if len(a) < 29 * 16000]
    if short:
        at, marks, parts = 0, [], []
        for _, a in short:
            marks.append({"start": at / 16000, "end": (at + len(a)) / 16000})
            parts += [a, np.zeros(4800, np.float32)]
            at += len(a) + 4800
        starts = [m["start"] for m in marks]
        segments, _ = batched.transcribe(np.concatenate(parts), language="ja", beam_size=5, word_timestamps=words,
                                         initial_prompt=prompt, batch_size=12, vad_filter=False, clip_timestamps=marks)
        for s in segments:
            i = bisect_right(starts, (s.start + s.end) / 2) - 1
            add(short[i][0].stem, s, starts[i])
    for p, a in sounds:
        if len(a) >= 29 * 16000:
            segments, _ = model.transcribe(a, language="ja", beam_size=5, word_timestamps=words,
                                           condition_on_previous_text=False, initial_prompt=prompt)
            for s in segments:
                add(p.stem, s, 0)
    Path(out).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(rows) - 1} rows in {out}")


def listing(which):
    import json
    heard = {}
    for ln in (OUT / "eve.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        f, *_, text = ln.split("\t")
        heard[f] = heard.get(f, "") + text
    for n in which or names():
        path = ROOT / f"script/eve/{n}.json"
        lines = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        print(f"# {n}")
        for i, texts, own, _ in voices(n):
            if own:
                print(f"  {lines[texts - 1]['id']} {lines[texts - 1]['speaker']}: {lines[texts - 1]['jp']!r}")
            print(f"{'     ' if own else '  ++ '}{i:02d} {heard.get(f'{n}_{i:02d}', '')}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("export", "transcribe", "list"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--words", action="store_true", help="one row per word")
    ap.add_argument("--prompt", help="names and terms the transcript should spell right")
    a = ap.parse_args()
    if a.what == "export":
        export()
    elif a.what == "transcribe":
        transcribe(a.args[0], a.args[1:], a.words, a.prompt)
    else:
        listing(a.args)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
