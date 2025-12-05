"""
Diffusion U-Net for Eastern Try-On Synthesis
Core model for generating realistic virtual try-on results
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
import math


class SinusoidalPositionEmbeddings(nn.Module):
    """Sinusoidal position embeddings for timestep encoding"""

    def __init__(self, dim):
        super().__init__()
        self.dim = dim

    def forward(self, time):
        device = time.device
        half_dim = self.dim // 2
        embeddings = math.log(10000) / (half_dim - 1)
        embeddings = torch.exp(torch.arange(half_dim, device=device) * -embeddings)
        embeddings = time[:, None] * embeddings[None, :]
        embeddings = torch.cat((embeddings.sin(), embeddings.cos()), dim=-1)
        return embeddings


class ResidualBlock(nn.Module):
    """Residual block with time embedding"""

    def __init__(self, in_channels, out_channels, time_emb_dim):
        super().__init__()
        self.time_mlp = nn.Linear(time_emb_dim, out_channels)

        self.conv1 = nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1)
        self.conv2 = nn.Conv2d(out_channels, out_channels, kernel_size=3, padding=1)

        self.norm1 = nn.GroupNorm(8, out_channels)
        self.norm2 = nn.GroupNorm(8, out_channels)

        if in_channels != out_channels:
            self.shortcut = nn.Conv2d(in_channels, out_channels, kernel_size=1)
        else:
            self.shortcut = nn.Identity()

    def forward(self, x, time_emb):
        h = self.conv1(x)
        h = self.norm1(h)
        h = h + self.time_mlp(time_emb)[:, :, None, None]
        h = F.relu(h)

        h = self.conv2(h)
        h = self.norm2(h)
        h = F.relu(h)

        return h + self.shortcut(x)


class AttentionBlock(nn.Module):
    """Self-attention block"""

    def __init__(self, channels):
        super().__init__()
        self.norm = nn.GroupNorm(8, channels)
        self.qkv = nn.Conv2d(channels, channels * 3, kernel_size=1)
        self.proj = nn.Conv2d(channels, channels, kernel_size=1)

    def forward(self, x):
        b, c, h, w = x.shape
        residual = x

        x = self.norm(x)
        qkv = self.qkv(x)
        q, k, v = qkv.chunk(3, dim=1)

        # Reshape for attention
        q = q.view(b, c, -1).permute(0, 2, 1)
        k = k.view(b, c, -1)
        v = v.view(b, c, -1).permute(0, 2, 1)

        # Attention
        attn = torch.bmm(q, k) * (c ** -0.5)
        attn = F.softmax(attn, dim=-1)
        out = torch.bmm(attn, v)

        # Reshape back
        out = out.permute(0, 2, 1).view(b, c, h, w)
        out = self.proj(out)

        return out + residual


class EasternTryOnDiffusion(nn.Module):
    """
    Diffusion Model for Eastern Try-On Synthesis

    Fine-tuned specifically for Eastern clothing characteristics:
    - Handles complex draping (sarees, dupattas)
    - Preserves intricate patterns and embroidery
    - Maintains textile authenticity (silk sheen, brocade texture)
    - Accurate garment-body alignment for diverse poses
    - Cultural authenticity in garment fit and fall

    Conditioning inputs:
    - Person pose and body shape
    - Garment features from VAE encoder
    - Semantic parsing map
    """

    def __init__(self, in_channels=3, conditioning_channels=512, diffusion_steps=50):
        super().__init__()
        self.in_channels = in_channels
        self.conditioning_channels = conditioning_channels
        self.diffusion_steps = diffusion_steps

        # Time embedding
        time_dim = 256
        self.time_mlp = nn.Sequential(
            SinusoidalPositionEmbeddings(time_dim),
            nn.Linear(time_dim, time_dim * 4),
            nn.GELU(),
            nn.Linear(time_dim * 4, time_dim)
        )

        # Conditioning encoder
        self.cond_encoder = nn.Sequential(
            nn.Linear(conditioning_channels, 512),
            nn.ReLU(),
            nn.Linear(512, 512)
        )

        # Encoder
        self.conv_in = nn.Conv2d(in_channels + 18 + 15, 64, kernel_size=3, padding=1)  # +pose +parsing

        self.down1 = nn.ModuleList([
            ResidualBlock(64, 128, time_dim),
            ResidualBlock(128, 128, time_dim)
        ])
        self.down_sample1 = nn.Conv2d(128, 128, kernel_size=4, stride=2, padding=1)

        self.down2 = nn.ModuleList([
            ResidualBlock(128, 256, time_dim),
            ResidualBlock(256, 256, time_dim),
            AttentionBlock(256)
        ])
        self.down_sample2 = nn.Conv2d(256, 256, kernel_size=4, stride=2, padding=1)

        self.down3 = nn.ModuleList([
            ResidualBlock(256, 512, time_dim),
            ResidualBlock(512, 512, time_dim),
            AttentionBlock(512)
        ])
        self.down_sample3 = nn.Conv2d(512, 512, kernel_size=4, stride=2, padding=1)

        # Bottleneck
        self.bottleneck = nn.ModuleList([
            ResidualBlock(512, 512, time_dim),
            AttentionBlock(512),
            ResidualBlock(512, 512, time_dim)
        ])

        # Decoder
        self.up_sample3 = nn.ConvTranspose2d(512, 512, kernel_size=4, stride=2, padding=1)
        self.up3 = nn.ModuleList([
            ResidualBlock(1024, 512, time_dim),
            ResidualBlock(512, 256, time_dim),
            AttentionBlock(256)
        ])

        self.up_sample2 = nn.ConvTranspose2d(256, 256, kernel_size=4, stride=2, padding=1)
        self.up2 = nn.ModuleList([
            ResidualBlock(512, 256, time_dim),
            ResidualBlock(256, 128, time_dim),
            AttentionBlock(128)
        ])

        self.up_sample1 = nn.ConvTranspose2d(128, 128, kernel_size=4, stride=2, padding=1)
        self.up1 = nn.ModuleList([
            ResidualBlock(256, 128, time_dim),
            ResidualBlock(128, 64, time_dim)
        ])

        # Output
        self.conv_out = nn.Sequential(
            nn.GroupNorm(8, 64),
            nn.ReLU(),
            nn.Conv2d(64, in_channels, kernel_size=3, padding=1)
        )

    def forward(self, x, timestep, pose, parsing, garment_features):
        """
        Forward diffusion pass
        Args:
            x: Noisy image [B, 3, H, W]
            timestep: Diffusion timestep [B]
            pose: Pose keypoint heatmaps [B, 18, H, W]
            parsing: Semantic parsing map [B, 15, H, W]
            garment_features: Encoded garment features [B, 512]
        Returns:
            Predicted noise [B, 3, H, W]
        """
        # Time embedding
        t_emb = self.time_mlp(timestep)

        # Condition encoding
        cond = self.cond_encoder(garment_features)

        # Concatenate inputs
        x_in = torch.cat([x, pose, parsing], dim=1)
        x_in = self.conv_in(x_in)

        # Add conditioning to time embedding
        t_emb = t_emb + cond

        # Encoder
        h1 = x_in
        for block in self.down1:
            h1 = block(h1, t_emb)
        h1_down = self.down_sample1(h1)

        h2 = h1_down
        for block in self.down2:
            if isinstance(block, ResidualBlock):
                h2 = block(h2, t_emb)
            else:
                h2 = block(h2)
        h2_down = self.down_sample2(h2)

        h3 = h2_down
        for block in self.down3:
            if isinstance(block, ResidualBlock):
                h3 = block(h3, t_emb)
            else:
                h3 = block(h3)
        h3_down = self.down_sample3(h3)

        # Bottleneck
        h = h3_down
        for block in self.bottleneck:
            if isinstance(block, ResidualBlock):
                h = block(h, t_emb)
            else:
                h = block(h)

        # Decoder with skip connections
        h = self.up_sample3(h)
        h = torch.cat([h, h3], dim=1)
        for block in self.up3:
            if isinstance(block, ResidualBlock):
                h = block(h, t_emb)
            else:
                h = block(h)

        h = self.up_sample2(h)
        h = torch.cat([h, h2], dim=1)
        for block in self.up2:
            if isinstance(block, ResidualBlock):
                h = block(h, t_emb)
            else:
                h = block(h)

        h = self.up_sample1(h)
        h = torch.cat([h, h1], dim=1)
        for block in self.up1:
            if isinstance(block, ResidualBlock):
                h = block(h, t_emb)
            else:
                h = block(h)

        # Output
        out = self.conv_out(h)
        return out

    def sample(self, pose, parsing, garment_features, num_steps=None):
        """
        Generate try-on image through denoising process
        Args:
            pose: Pose keypoint heatmaps [B, 18, H, W]
            parsing: Semantic parsing map [B, 15, H, W]
            garment_features: Encoded garment features [B, 512]
            num_steps: Number of diffusion steps (default: self.diffusion_steps)
        Returns:
            Generated try-on image [B, 3, H, W]
        """
        if num_steps is None:
            num_steps = self.diffusion_steps

        device = pose.device
        batch_size = pose.shape[0]
        h, w = pose.shape[2], pose.shape[3]

        # Start from random noise
        x = torch.randn(batch_size, self.in_channels, h, w, device=device)

        # Iterative denoising
        with torch.no_grad():
            for t in reversed(range(num_steps)):
                timestep = torch.full((batch_size,), t, device=device, dtype=torch.long)
                noise_pred = self.forward(x, timestep, pose, parsing, garment_features)

                # Simplified DDPM sampling
                alpha = 1.0 - (t / num_steps)
                alpha_prev = 1.0 - ((t - 1) / num_steps) if t > 0 else 1.0

                x = (x - ((1 - alpha) / torch.sqrt(torch.tensor(1 - alpha))) * noise_pred)
                x = x / torch.sqrt(torch.tensor(alpha_prev))

                if t > 0:
                    noise = torch.randn_like(x)
                    x = x + torch.sqrt(torch.tensor(1 - alpha_prev)) * noise

        return torch.clamp(x, -1, 1)
