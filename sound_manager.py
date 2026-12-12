import ctypes
import math
import os
import struct
import sys
import time
import wave

if sys.platform == "win32":
    import winsound

_WAV_SOUNDS = {}
_MCI_SOUNDS = {}
_ENABLED = True
_INITIALIZED = False


def set_sound_enabled(enabled: bool):
    global _ENABLED
    _ENABLED = bool(enabled)


def _find_sounds_dir():
    from models import get_app_dir as _gad; base_dir = _gad()
    candidates = [
        os.path.join(base_dir, "assets", "sounds"),
        os.path.join(os.path.dirname(base_dir), "assets", "sounds"),
    ]
    for path in candidates:
        if os.path.isdir(path):
            return path
    os.makedirs(candidates[0], exist_ok=True)
    return candidates[0]


def _ensure_star_wav(sounds_dir):
    for ext in (".mp3", ".wav", ".ogg"):
        if os.path.isfile(os.path.join(sounds_dir, f"star{ext}")) or os.path.isfile(os.path.join(sounds_dir, f"Star{ext}")):
            return
    star_path = os.path.join(sounds_dir, "star.wav")
    sr = 44100
    n = int(sr * 0.28)
    samples = []
    for i in range(n):
        t = i / sr
        if t < 0.085:
            dt = t
            val = math.sin(2 * math.pi * 987.77 * dt) * math.exp(-dt * 22.0) * 0.55
        else:
            dt = t - 0.085
            val = (
                math.sin(2 * math.pi * 1318.51 * dt) * 0.55
                + math.sin(2 * math.pi * 2637.02 * dt) * 0.18
            ) * math.exp(-dt * 14.0)
        samples.append(val)

    with wave.open(star_path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        frames = bytearray()
        for s in samples:
            clamped = max(-1.0, min(1.0, s))
            frames.extend(struct.pack("<h", int(clamped * 32767)))
        wf.writeframes(frames)


def _find_sound_file(sounds_dir, base_name):
    target = base_name.lower()
    found_mp3 = None
    for fname in os.listdir(sounds_dir):
        stem, ext = os.path.splitext(fname)
        full = os.path.join(sounds_dir, fname)
        if stem.lower() == target and os.path.getsize(full) >= 500:
            if ext.lower() == ".wav":
                return full
            elif ext.lower() == ".mp3":
                found_mp3 = full
    return found_mp3


def init_sounds():
    global _INITIALIZED
    _INITIALIZED = True
    sounds_dir = _find_sounds_dir()
    _ensure_star_wav(sounds_dir)

    aliases = {
        "move": ["move"],
        "capture": ["capture"],
        "castle": ["castle", "move"],
        "check": ["check"],
        "error": ["error"],
        "star": ["star"],
        "win": ["win", "victory"],
    }

    mci = ctypes.windll.winmm.mciSendStringW if sys.platform == "win32" else None

    for kind, names in aliases.items():
        filepath = None
        for n in names:
            filepath = _find_sound_file(sounds_dir, n)
            if filepath:
                break
        if not filepath:
            continue

        if filepath.lower().endswith(".wav"):
            _WAV_SOUNDS[kind] = filepath
            print(f"[SOUND] WAV-fast '{kind}' -> {os.path.basename(filepath)}")
        elif mci:
            slots = []
            for slot_idx in range(2):
                alias = f"wc_{kind}_{slot_idx}"
                mci(f"close {alias}", None, 0, 0)
                mci(f'open "{filepath}" alias {alias}', None, 0, 0)
                slots.append(alias)
            _MCI_SOUNDS[kind] = {"slots": slots, "idx": 0}
            print(f"[SOUND] MCI '{kind}' -> {os.path.basename(filepath)}")

_LAST_CAPTURE_TS = 0.0

def play_chess_sound(kind="move"):
    global _LAST_CAPTURE_TS
    if not _ENABLED:
        return
    if not _INITIALIZED:
        init_sounds()

    if sys.platform != "win32":
        return

    now = time.monotonic()
    # Не даём мгновенному звуку шаха или автоответа оборвать звук взятия в первые 130 мс
    if kind in ("move", "check") and (now - _LAST_CAPTURE_TS) < 0.13:
        return

    if kind == "capture":
        _LAST_CAPTURE_TS = now

    # 1. Мгновенное воспроизведение WAV (0 мс задержки)
    wav_path = _WAV_SOUNDS.get(kind)
    if wav_path and os.path.isfile(wav_path):
        winsound.PlaySound(wav_path, winsound.SND_FILENAME | winsound.SND_ASYNC)
        return

    # 2. Предзагруженный MP3 через MCI
    entry = _MCI_SOUNDS.get(kind)
    if not entry and kind != "win":
        wav_fallback = _WAV_SOUNDS.get("move")
        if wav_fallback and os.path.isfile(wav_fallback):
            winsound.PlaySound(wav_fallback, winsound.SND_FILENAME | winsound.SND_ASYNC)
            return
        entry = _MCI_SOUNDS.get("move")

    if entry:
        mci = ctypes.windll.winmm.mciSendStringW
        idx = entry["idx"]
        alias = entry["slots"][idx]
        entry["idx"] = (idx + 1) % len(entry["slots"])
        mci(f"seek {alias} to start", None, 0, 0)
        mci(f"play {alias}", None, 0, 0)
