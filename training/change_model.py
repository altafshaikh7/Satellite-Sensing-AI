"""CD-V1 architecture recovered from the user's Kaggle training source.

783,425 parameters. Random initialization only; no checkpoint or runtime approval.
Source: SatQuery-AI-CD-V1-Training, reviewed Phase N, December 2026.
"""
import torch
from torch import nn
from torch.nn import functional as F


class ConvBlock(nn.Module):
    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.block = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, 3, padding=1, bias=False),
            nn.GroupNorm(4, out_channels), nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, 3, padding=1, bias=False),
            nn.GroupNorm(4, out_channels), nn.ReLU(inplace=True))

    def forward(self, x):
        return self.block(x)


class SharedEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        self.e1 = ConvBlock(3, 16)
        self.e2 = ConvBlock(16, 32)
        self.e3 = ConvBlock(32, 64)
        self.e4 = ConvBlock(64, 128)
        self.pool = nn.MaxPool2d(2)

    def forward(self, x):
        f1 = self.e1(x)
        f2 = self.e2(self.pool(f1))
        f3 = self.e3(self.pool(f2))
        f4 = self.e4(self.pool(f3))
        return f1, f2, f3, f4


class UpBlock(nn.Module):
    def __init__(self, in_channels, skip_channels, out_channels):
        super().__init__()
        self.conv = ConvBlock(in_channels + skip_channels, out_channels)

    def forward(self, x, skip):
        x = F.interpolate(x, size=skip.shape[-2:], mode='bilinear', align_corners=False)
        return self.conv(torch.cat([x, skip], dim=1))


class SatQuerySiameseUNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder = SharedEncoder()
        self.bridge = ConvBlock(128, 128)
        self.up3 = UpBlock(128, 64, 64)
        self.up2 = UpBlock(64, 32, 32)
        self.up1 = UpBlock(32, 16, 16)
        self.head = nn.Conv2d(16, 1, 1)

    def forward(self, before, after):
        if before.shape != after.shape:
            raise ValueError('Input shapes differ')
        if before.ndim != 4 or before.shape[1] != 3 or min(before.shape[-2:]) < 8:
            raise ValueError('Expected NCHW RGB images at least 8x8')
        a, b = self.encoder(before), self.encoder(after)
        d1, d2, d3, d4 = [torch.abs(x-y) for x, y in zip(a, b)]
        return self.head(self.up1(self.up2(self.up3(self.bridge(d4), d3), d2), d1))
