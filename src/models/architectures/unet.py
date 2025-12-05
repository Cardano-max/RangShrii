"""
U-Net Architecture for Eastern Garment Segmentation
Fine-tuned to segment various Eastern clothing types with high precision
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class DoubleConv(nn.Module):
    """Double convolution block"""

    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.double_conv = nn.Sequential(
            nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True),
            nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1),
            nn.BatchNorm2d(out_channels),
            nn.ReLU(inplace=True)
        )

    def forward(self, x):
        return self.double_conv(x)


class Down(nn.Module):
    """Downscaling with maxpool then double conv"""

    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.maxpool_conv = nn.Sequential(
            nn.MaxPool2d(2),
            DoubleConv(in_channels, out_channels)
        )

    def forward(self, x):
        return self.maxpool_conv(x)


class Up(nn.Module):
    """Upscaling then double conv"""

    def __init__(self, in_channels, out_channels):
        super().__init__()
        self.up = nn.ConvTranspose2d(in_channels, in_channels // 2, kernel_size=2, stride=2)
        self.conv = DoubleConv(in_channels, out_channels)

    def forward(self, x1, x2):
        x1 = self.up(x1)
        # Handle size mismatch
        diffY = x2.size()[2] - x1.size()[2]
        diffX = x2.size()[3] - x1.size()[3]
        x1 = F.pad(x1, [diffX // 2, diffX - diffX // 2,
                        diffY // 2, diffY - diffY // 2])
        x = torch.cat([x2, x1], dim=1)
        return self.conv(x)


class EasternGarmentUNet(nn.Module):
    """
    U-Net for Eastern Garment Segmentation

    This model is fine-tuned on a diverse dataset of Eastern clothing including:
    - Sarees and lehengas (Indian)
    - Kimonos and yukatas (Japanese)
    - Hanboks (Korean)
    - Cheongsams and qipaos (Chinese)
    - Ao dai (Vietnamese)
    - Various other traditional Eastern garments

    Outputs 15-class segmentation mask for precise garment parsing
    """

    def __init__(self, in_channels=3, out_channels=15):
        super().__init__()
        self.in_channels = in_channels
        self.out_channels = out_channels

        # Encoder
        self.inc = DoubleConv(in_channels, 64)
        self.down1 = Down(64, 128)
        self.down2 = Down(128, 256)
        self.down3 = Down(256, 512)
        self.down4 = Down(512, 1024)

        # Decoder
        self.up1 = Up(1024, 512)
        self.up2 = Up(512, 256)
        self.up3 = Up(256, 128)
        self.up4 = Up(128, 64)

        # Output layer
        self.outc = nn.Conv2d(64, out_channels, kernel_size=1)

    def forward(self, x):
        """
        Forward pass
        Args:
            x: Input image tensor [B, 3, H, W]
        Returns:
            Segmentation mask [B, 15, H, W]
        """
        # Encoding path
        x1 = self.inc(x)
        x2 = self.down1(x1)
        x3 = self.down2(x2)
        x4 = self.down3(x3)
        x5 = self.down4(x4)

        # Decoding path with skip connections
        x = self.up1(x5, x4)
        x = self.up2(x, x3)
        x = self.up3(x, x2)
        x = self.up4(x, x1)

        # Output
        logits = self.outc(x)
        return logits

    def predict(self, x):
        """
        Inference method with softmax
        Args:
            x: Input image tensor [B, 3, H, W]
        Returns:
            Segmentation probabilities [B, 15, H, W]
        """
        with torch.no_grad():
            logits = self.forward(x)
            probs = F.softmax(logits, dim=1)
        return probs

    def get_segmentation_classes(self):
        """Return segmentation class names"""
        return [
            'background',
            'head',
            'torso',
            'arms',
            'legs',
            'garment_upper',
            'garment_lower',
            'drape_fabric',  # For sarees, dupattas
            'embellishments',
            'collar_neckline',
            'sleeves',
            'hem_border',
            'accessories',
            'jewelry',
            'other'
        ]
