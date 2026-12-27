"""Basic tier inference: load the local SmallUNet checkpoint and separate a file.

Heavy libraries are imported inside the functions.
"""

from __future__ import annotations

import os

from . import audio_io, local_checkpoint, local_model
from .local_checkpoint import (  # noqa: F401  (re-exported for callers/tests)
    LocalCheckpointNotFoundError,
    LocalModelConfigError,
    LocalModelError,
)
from .model import Stem

# Output file names for the two stems.
_OUTPUT_FILENAMES = {
    Stem.VOCALS: "vocals.wav",
    Stem.BACKGROUND: "background.wav",
}

_TORCH_MISSING_MESSAGE = (
    "PyTorch is required to run the local prototype adapter but is not installed "
    "in this environment."
)


class LocalDependencyError(LocalModelError):
    """torch is not installed."""


def _safe_torch_load(torch, checkpoint_path):
    """Load a checkpoint with weights_only=True for safety."""
    return torch.load(checkpoint_path, map_location="cpu", weights_only=True)


def load_local_model(use_best_model: bool):
    """Build the model and load the checkpoint. The path stays on the server."""
    checkpoint_path = local_checkpoint.resolve_checkpoint_path(use_best_model)
    try:
        import torch
    except ImportError as exc:
        raise LocalDependencyError(_TORCH_MISSING_MESSAGE) from exc

    model = local_model.build_model()
    state = _safe_torch_load(torch, checkpoint_path)
    if isinstance(state, dict) and "model_state_dict" in state:
        state_dict = state["model_state_dict"]
    else:
        state_dict = state
    model.load_state_dict(state_dict)
    model.eval()
    model = model.to(memory_format=torch.channels_last)
    return model


def _predict_mask(model, mag_tensor, chunk_frames=256, overlap=16, batch_size=4):
    """Run the model on 256-frame chunks to keep memory low."""
    import torch

    F, Tt = mag_tensor.shape[-2:]
    step = chunk_frames - 2 * overlap
    pad = (-Tt) % step
    x = torch.nn.functional.pad(mag_tensor, (overlap, overlap + pad))
    out = torch.empty(1, 1, F, Tt + pad)
    starts = list(range(0, x.shape[-1] - chunk_frames + 1, step))
    with torch.inference_mode():
        for i in range(0, len(starts), batch_size):
            sl = starts[i:i + batch_size]
            b = torch.cat([x[..., s:s + chunk_frames] for s in sl], 0).contiguous(
                memory_format=torch.channels_last)
            m = model(b)
            for j, s in enumerate(sl):
                out[..., s:s + step] = m[j:j + 1, :, :, overlap:overlap + step]
    return out[..., :Tt]


def separate_waveform(model, waveform):
    """Separate a mono waveform into (vocals, background)."""
    import numpy as np
    import torch

    spectrogram = audio_io.stft(waveform)
    magnitude = np.abs(spectrogram)
    magnitude_tensor = torch.from_numpy(magnitude)[None, None, :, :]

    mask = _predict_mask(model, magnitude_tensor)[0, 0].cpu().numpy()

    vocals_spec = mask * spectrogram
    length = len(waveform)
    vocals_wave = audio_io.istft(vocals_spec, length=length)
    background_wave = waveform - vocals_wave
    return vocals_wave, background_wave


def run_local_separation(
    input_path: str, output_dir: str, *, use_best_model: bool
) -> dict[Stem, str]:
    """Separate input_path and write vocals.wav and background.wav to output_dir."""
    model = load_local_model(use_best_model)
    waveform = audio_io.load_mono(input_path)
    vocals_wave, background_wave = separate_waveform(model, waveform)

    os.makedirs(output_dir, exist_ok=True)
    outputs: dict[Stem, str] = {}
    for stem, wave in (
        (Stem.VOCALS, vocals_wave),
        (Stem.BACKGROUND, background_wave),
    ):
        destination = os.path.join(output_dir, _OUTPUT_FILENAMES[stem])
        audio_io.save_wav(destination, wave)
        outputs[stem] = destination
    return outputs
