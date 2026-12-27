"""SmallUNet: predicts a vocals mask from a magnitude spectrogram.

torch is imported lazily, so importing this module stays cheap.
"""

from __future__ import annotations

# STFT settings; must match the training code.
SAMPLE_RATE = 22050
N_FFT = 1024
HOP_LENGTH = 256

# One magnitude channel in, one mask channel out.
INPUT_CHANNELS = 1
MASK_CHANNELS = 1


def _import_torch():
    """Import torch only when a model is built."""
    try:
        import torch
        import torch.nn as nn
        import torch.nn.functional as F
    except ImportError as exc:  # pragma: no cover - environment dependent
        raise RuntimeError(
            "PyTorch is required to build the local prototype model but is not "
            "installed in this environment."
        ) from exc
    return torch, nn, F


def build_model():
    """Build an untrained SmallUNet. Layer names must match the checkpoint."""
    torch, nn, F = _import_torch()

    def conv_block(in_ch: int, out_ch: int):
        # Two 3x3 convolutions; padding keeps the size.
        return nn.Sequential(
            nn.Conv2d(in_ch, out_ch, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_ch, out_ch, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
        )

    class SmallUNet(nn.Module):
        """U-Net with 16/32/64 channels; outputs a vocals mask in [0, 1]."""

        def __init__(self) -> None:
            super().__init__()
            # Encoder
            self.enc1 = conv_block(INPUT_CHANNELS, 16)
            self.enc2 = conv_block(16, 32)
            self.pool = nn.MaxPool2d(kernel_size=2)
            # Bottleneck
            self.bottleneck = conv_block(32, 64)
            # Decoder: upsampled channels + skip channels
            self.dec2 = conv_block(64 + 32, 32)
            self.dec1 = conv_block(32 + 16, 16)
            # 1x1 convolution to a single mask channel
            self.out_conv = nn.Conv2d(16, MASK_CHANNELS, kernel_size=1)

        def _up_to(self, x, skip):
            # Resize to the skip tensor (513 is odd), then concatenate.
            x = F.interpolate(x, size=skip.shape[-2:], mode="nearest")
            return torch.cat([x, skip], dim=1)

        def forward(self, x):
            input_size = x.shape[-2:]
            e1 = self.enc1(x)
            e2 = self.enc2(self.pool(e1))
            b = self.bottleneck(self.pool(e2))
            d2 = self.dec2(self._up_to(b, e2))
            d1 = self.dec1(self._up_to(d2, e1))
            mask = torch.sigmoid(self.out_conv(d1))
            if mask.shape[-2:] != input_size:
                mask = F.interpolate(mask, size=input_size, mode="nearest")
            return mask

    return SmallUNet()
