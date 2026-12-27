"""Professional tier: Demucs htdemucs_ft, vocals specialist only.

Background is the mix minus the vocals. Heavy libraries are imported lazily.
"""

from __future__ import annotations

import os

from .model import Stem

_OUTPUT_FILENAMES = {
    Stem.VOCALS: "vocals.wav",
    Stem.BACKGROUND: "background.wav",
}

DEMUCS_MODEL = "htdemucs_ft"

_CACHE: dict = {}


def _device():
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


def _load_vocals_model():
    """Load and cache only the vocals specialist from the htdemucs_ft bag."""
    if "model" not in _CACHE:
        import torch
        from demucs.pretrained import get_model

        bag = get_model(DEMUCS_MODEL)
        bag.eval()

        vocals_idx = bag.sources.index("vocals")
        specialist_idx = next(
            i for i, w in enumerate(bag.weights) if w[vocals_idx] == 1.0
        )
        sub = bag.models[specialist_idx].eval()
        sub = sub.to(memory_format=torch.channels_last)
        _CACHE["model"] = sub
        _CACHE["vocals_idx"] = sub.sources.index("vocals")
        _CACHE["sr"] = sub.samplerate
    return _CACHE["model"], _CACHE["vocals_idx"], _CACHE["sr"]


def run_demucs_separation(input_path: str, output_dir: str) -> dict[Stem, str]:
    """Separate input_path into vocals and background with the vocals specialist."""
    import librosa
    import soundfile as sf
    import torch
    from demucs.apply import apply_model

    torch.set_num_threads(os.cpu_count() or 4)

    model, vocals_idx, sr_model = _load_vocals_model()
    device = _device()
    model.to(device)

    wav_np, sr = librosa.load(input_path, sr=None, mono=False)
    if wav_np.ndim == 1:
        wav_np = wav_np[None, :]
    wav = torch.from_numpy(wav_np).float()

    if sr != sr_model:
        wav = torch.from_numpy(
            librosa.resample(wav.numpy(), orig_sr=sr, target_sr=sr_model)
        ).float()
        sr = sr_model

    if wav.shape[0] == 1:
        wav = wav.expand(2, -1)

    ref = wav.mean(0)
    wav_norm = (wav - ref.mean()) / (ref.std() + 1e-8)

    seg = getattr(model, "segment", 7.8)

    with torch.inference_mode():
        sources = apply_model(
            model, wav_norm[None], device=device,
            shifts=0, overlap=0.1, progress=False,
            num_workers=0, segment=seg,
        )

    sources = sources[0] * ref.std() + ref.mean()
    vocals = sources[vocals_idx].cpu().numpy().T

    background = wav.numpy().T - vocals

    os.makedirs(output_dir, exist_ok=True)
    outputs: dict[Stem, str] = {}

    vocals_path = os.path.join(output_dir, _OUTPUT_FILENAMES[Stem.VOCALS])
    sf.write(vocals_path, vocals, sr)
    outputs[Stem.VOCALS] = vocals_path

    bg_path = os.path.join(output_dir, _OUTPUT_FILENAMES[Stem.BACKGROUND])
    sf.write(bg_path, background, sr)
    outputs[Stem.BACKGROUND] = bg_path

    return outputs
