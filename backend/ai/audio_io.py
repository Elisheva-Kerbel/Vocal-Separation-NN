"""Audio helpers: load, STFT, iSTFT and save. Heavy libraries are imported lazily."""

from __future__ import annotations

# STFT settings, shared with local_model.
from .local_model import HOP_LENGTH, N_FFT, SAMPLE_RATE  # noqa: F401  (re-exported)


class AudioBuffer:
    """Placeholder used by the benchmark CLI."""


def load_audio(source: str) -> AudioBuffer:
    """Not implemented; the inference adapter uses load_mono below."""
    raise NotImplementedError("Audio decoding is implemented in Phase 1 task P1-003.")


def save_audio(buffer: AudioBuffer, destination: str) -> None:
    """Not implemented; the inference adapter uses save_wav below."""
    raise NotImplementedError("Audio encoding is implemented in Phase 1 task P1-003.")


# --- Helpers used by the Basic inference adapter ------------------------------


def load_mono(source: str, sample_rate: int = SAMPLE_RATE):
    """Load a file as a mono waveform at sample_rate."""
    import librosa

    waveform, _ = librosa.load(source, sr=sample_rate, mono=True)
    return waveform


def stft(waveform):
    """Complex STFT of a mono waveform (librosa, lazy import)."""
    import librosa

    return librosa.stft(waveform, n_fft=N_FFT, hop_length=HOP_LENGTH)


def istft(spectrogram, length: int | None = None):
    """Inverse STFT back to a waveform, optionally to a fixed ``length``."""
    import librosa

    return librosa.istft(spectrogram, hop_length=HOP_LENGTH, length=length)


def save_wav(destination: str, waveform, sample_rate: int = SAMPLE_RATE) -> None:
    """Write a mono waveform as WAV, clipped to [-1, 1]."""
    import numpy as np
    import soundfile as sf

    sf.write(destination, np.clip(waveform, -1.0, 1.0), sample_rate)
