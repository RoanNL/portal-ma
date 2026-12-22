#!/usr/bin/env python3
"""Transcrição local de áudio (reuniões, check-ins, problemas, atendimentos), sem Fireflies.
Roda no próprio Mac (Apple Silicon, MLX). O áudio não sai do escritório.
Uso:  uv run -q --with mlx-whisper --with imageio-ffmpeg python transcrever.py <áudio ou pasta> [--refazer]
Grava "<áudio>.md" ao lado de cada arquivo (texto com marcação de tempo). Pula o que já tem .md.
Modelo: mlx-community/whisper-large-v3-turbo (baixado uma vez para ~/.cache/huggingface)."""

import os, sys, time, pathlib, datetime
import imageio_ffmpeg

b = pathlib.Path.home() / ".mataide-transcricao/bin"
b.mkdir(parents=True, exist_ok=True)
import shutil

f = b / "ffmpeg"
if not f.exists() or f.is_symlink():
    if f.is_symlink():
        f.unlink()
    shutil.copy2(imageio_ffmpeg.get_ffmpeg_exe(), f)
    f.chmod(0o755)
os.environ["PATH"] = str(b) + os.pathsep + os.environ.get("PATH", "")
import mlx_whisper

MOD = os.environ.get("MODELO", "mlx-community/whisper-large-v3-turbo")
EXT = {
    ".webm",
    ".m4a",
    ".mp3",
    ".wav",
    ".ogg",
    ".opus",
    ".mp4",
    ".aac",
    ".mpeg",
    ".mpga",
}


def hms(s):
    s = int(s)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def um(a, refazer=False):
    out = a.with_name(a.name + ".md")
    if out.exists() and not refazer:
        return "já tinha"
    t = time.time()
    r = mlx_whisper.transcribe(
        str(a),
        path_or_hf_repo=MOD,
        language="pt",
        condition_on_previous_text=False,
        word_timestamps=True,
        hallucination_silence_threshold=2.0,
        no_speech_threshold=0.6,
    )
    L = [
        f"# Transcrição: {a.name}",
        "",
        f"Transcrito neste Mac em {datetime.datetime.now():%d/%m/%Y %H:%M} (modelo {MOD.split('/')[-1]}, local, sem Fireflies). Conferir nomes próprios e números.",
        "",
    ]
    L += [
        f"[{hms(s['start'])}] {s['text'].strip()}"
        for s in r.get("segments", [])
        if s["text"].strip()
        and not (
            s.get("no_speech_prob", 0) > 0.6
            or (len(s["text"].split()) <= 2 and s.get("avg_logprob", 0) < -0.7)
        )
    ]
    out.write_text("\n".join(L) + "\n", encoding="utf-8")
    return f"ok em {time.time() - t:.0f}s"


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    p = pathlib.Path(sys.argv[1])
    ref = "--refazer" in sys.argv
    A = (
        [p]
        if p.is_file()
        else sorted(
            x
            for x in p.rglob("*")
            if x.suffix.lower() in EXT and not x.name.startswith(".")
        )
    )
    for a in A:
        print(a.name, "->", um(a, ref), flush=True)
