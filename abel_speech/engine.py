"""Core text normalization and waveform synthesis for Abel Speech."""

import math
import random
import re
import struct
import wave
from pathlib import Path
from typing import Iterable, Union


VOWELS = {
    "AA": (730, 1090, 2440),
    "AE": (660, 1720, 2410),
    "AH": (640, 1190, 2390),
    "AO": (570, 840, 2410),
    "EH": (530, 1840, 2480),
    "IH": (400, 1990, 2550),
    "IY": (270, 2290, 3010),
    "UH": (440, 1020, 2240),
    "UW": (300, 870, 2240),
    "ER": (480, 1350, 1690),
}

DIGraphS = {
    "ee": "IY",
    "ea": "IY",
    "oo": "UW",
    "oa": "OW",
    "ai": "EY",
    "ay": "EY",
    "au": "AO",
    "ou": "AW",
    "ow": "OW",
    "oi": "OY",
    "oy": "OY",
    "th": "TH",
    "sh": "SH",
    "ch": "CH",
    "ph": "F",
    "ng": "NG",
}

COMMON_WORDS = {
    "the": "DH AH",
    "a": "AH",
    "i": "AY",
    "is": "IH Z",
    "am": "AE M",
    "are": "AA R",
    "to": "T UW",
    "of": "AH V",
    "and": "AE N D",
    "from": "F R AH M",
    "with": "W IH TH",
    "hello": "HH EH L OW",
    "abel": "EY B EH L",
    "speech": "S P IY CH",
    "artificial": "AA R T AH F IH SH AH L",
    "voice": "V OY S",
    "this": "DH IH S",
    "that": "DH AE T",
    "you": "Y UW",
    "we": "W IY",
    "they": "DH EY",
    "in": "IH N",
    "on": "AA N",
    "for": "F AO R",
    "can": "K AE N",
    "make": "M EY K",
    "speak": "S P IY K",
}

LETTER_PHONEMES = {
    "b": "B", "c": "K", "d": "D", "f": "F", "g": "G",
    "h": "HH", "j": "JH", "k": "K", "l": "L", "m": "M",
    "n": "N", "p": "P", "r": "R", "s": "S", "t": "T",
    "v": "V", "w": "W", "x": "K S", "y": "Y", "z": "Z",
}

VOWEL_LETTERS = {
    "a": "AE",
    "e": "EH",
    "i": "IH",
    "o": "AA",
    "u": "AH",
}

COMPOSITE = {
    "EY": (570, 1800, 2400),
    "OW": (500, 900, 2300),
    "AY": (630, 1200, 2550),
    "AW": (650, 900, 2400),
    "OY": (450, 1750, 2300),
}

VOICE_PITCH = {"low": 105.0, "normal": 145.0, "high": 210.0}


def normalize_text(text: str) -> str:
    text = text.lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^a-z0-9\s.,!?'-]", " ", text)
    return text.strip()


def grapheme_to_phonemes(word: str) -> list[str]:
    word = re.sub(r"[^a-z']", "", word.lower())
    if not word:
        return []
    if word in COMMON_WORDS:
        return COMMON_WORDS[word].split()

    result: list[str] = []
    i = 0
    while i < len(word):
        pair = word[i:i + 2]
        if pair in DIGraphS:
            phoneme = DIGraphS[pair]
            result.append(phoneme)
            i += 2
        elif word[i] in VOWEL_LETTERS:
            result.append(VOWEL_LETTERS[word[i]])
            i += 1
        else:
            result.extend(LETTER_PHONEMES.get(word[i], "").split())
            i += 1

    if result and result[-1] in {"S", "Z"}:
        pass
    return result


def text_to_phonemes(text: str) -> list[str]:
    normalized = normalize_text(text)
    phonemes: list[str] = []
    for token in re.findall(r"[a-z]+(?:'[a-z]+)?|[.,!?]", normalized):
        if token in {".", ",", "!", "?"}:
            phonemes.append({"." : "PERIOD", ",": "COMMA", "!": "EXCLAMATION", "?": "QUESTION"}[token])
        else:
            phonemes.extend(grapheme_to_phonemes(token))
            phonemes.append("WORD_BOUNDARY")
    return phonemes


def _glottal_source(t: float, pitch: float) -> float:
    phase = (t * pitch) % 1.0
    return 0.75 * math.sin(math.tau * phase) + 0.25 * math.sin(math.tau * 2 * phase)


def _formant_envelope(
    duration: float,
    sample_rate: int,
    pitch: float,
    formants: tuple[int, int, int],
) -> Iterable[float]:
    rng = random.Random(int(pitch * 1000))
    smooth_noise = 0.0
    for i in range(int(duration * sample_rate)):
        t = i / sample_rate
        attack = min(1.0, t / 0.012)
        release = min(1.0, (duration - t) / 0.018)
        envelope = attack * release
        fundamental = _glottal_source(t, pitch)
        sample = 0.0
        for index, formant in enumerate(formants, start=1):
            bandwidth = 70 + index * 25
            sample += fundamental * math.exp(-((bandwidth / 1000.0) ** 2)) * math.sin(
                math.tau * formant * t
            ) / (index + 1)
        noise = rng.uniform(-1.0, 1.0)
        smooth_noise = 0.95 * smooth_noise + 0.05 * noise
        yield max(-1.0, min(1.0, (0.42 * sample + 0.025 * smooth_noise) * envelope))


def synthesize(
    text: str,
    output: Union[str, Path],
    *,
    voice: str = "normal",
    sample_rate: int = 22050,
) -> Path:
    if not text or not normalize_text(text):
        raise ValueError("text must contain at least one supported character")
    if voice not in VOICE_PITCH:
        raise ValueError("voice must be 'low', 'normal', or 'high'")
    if sample_rate < 8000 or sample_rate > 48000:
        raise ValueError("sample_rate must be between 8000 and 48000")

    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pitch = VOICE_PITCH[voice]
    rng = random.Random(17)
    samples: list[float] = []
    phonemes = text_to_phonemes(text)

    voiced = set(VOWELS) | set(COMPOSITE) | {"R", "L", "W", "Y", "M", "N", "NG", "V", "Z"}
    noisies = {"F", "S", "SH", "TH", "HH"}
    stops = {"B", "D", "G", "K", "P", "T", "CH", "JH"}

    for index, phoneme in enumerate(phonemes):
        if phoneme == "WORD_BOUNDARY":
            samples.extend([0.0] * int(0.035 * sample_rate))
        elif phoneme == "COMMA":
            samples.extend([0.0] * int(0.12 * sample_rate))
        elif phoneme in {"PERIOD", "EXCLAMATION", "QUESTION"}:
            samples.extend([0.0] * int(0.28 * sample_rate))
        elif phoneme in voiced:
            formants = COMPOSITE.get(phoneme) or VOWELS.get(phoneme)
            if formants is None:
                formants = (500, 1500, 2450)
            duration = 0.075 if phoneme in {"R", "L", "W", "Y", "M", "N", "NG"} else 0.11
            pitch_motion = 2.5 * math.sin(math.pi * index / max(1, len(phonemes)))
            samples.extend(_formant_envelope(duration, sample_rate, pitch + pitch_motion, formants))
        elif phoneme in stops:
            duration = 0.055 if phoneme not in {"CH", "JH"} else 0.085
            count = int(duration * sample_rate)
            burst = rng.uniform(0.18, 0.28)
            for i in range(count):
                t = i / sample_rate
                envelope = max(0.0, 1.0 - t / duration)
                noise = rng.uniform(-1.0, 1.0)
                samples.append(noise * burst * envelope)
        elif phoneme in noisies:
            duration = 0.085
            count = int(duration * sample_rate)
            for i in range(count):
                t = i / sample_rate
                envelope = min(1.0, t / 0.012) * min(1.0, (duration - t) / 0.018)
                samples.append(rng.uniform(-0.22, 0.22) * envelope)
        else:
            samples.extend([0.0] * int(0.05 * sample_rate))

    peak = max((abs(sample) for sample in samples), default=1.0)
    scale = 0.88 / max(peak, 1e-9)
    pcm = bytearray()
    for sample in samples:
        value = int(max(-32768, min(32767, sample * scale * 32767)))
        pcm.extend(struct.pack("<h", value))

    with wave.open(str(output), "wb") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        wav_file.writeframes(pcm)

    return output
