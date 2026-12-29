# Abel Speech

A small, dependency-free text-to-speech engine written from scratch in Python.
It turns text into a WAV file using a built-in grapheme-to-phoneme parser and
formant-based waveform synthesis; it does not call an online API or a system
TTS service.

## Features

- Pure Python implementation with no third-party runtime dependencies
- English grapheme-to-phoneme approximation
- Formant vowel synthesis and synthesized consonants
- WAV file output
- Importable Python API and command-line interface

## Install

```bash
git clone https://github.com/henn21439-lab/abel-speech.git
cd abel-speech
python -m pip install -e .
```

## Usage

Generate speech:

```bash
abel-speech "Hello, I am Abel, an artificial voice." -o hello.wav
```

Or use the module:

```bash
python -m abel_speech "This is speech made from scratch." -o speech.wav
```

Python API:

```python
from abel_speech import synthesize

synthesize("Hello from Abel Speech.", "hello.wav")
```

## Options

```text
--output, -o  WAV file path (default: speech.wav)
--voice       Voice pitch: low, normal, or high
--sample-rate Audio sample rate (default: 22050)
```

## How it works

Abel normalizes the input text, groups it into words and phonemes, then
synthesizes each phoneme as either a voiced source waveform (for vowels and
sonorants) or a filtered noise/stop transient (for consonants). A simple
prosody model controls pauses and pitch movement. The samples are encoded as
16-bit PCM into a standards-compliant WAV file using only the Python standard
library.
