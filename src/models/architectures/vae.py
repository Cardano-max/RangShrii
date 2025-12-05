"""
VAE Architecture for Eastern Garment Feature Encoding
Captures complex patterns, textures, and drape of Eastern clothing
"""

import torch
import torch.nn as nn
import torch.nn.functional as F


class EasternGarmentVAE(nn.Module):
    """
    Variational Autoencoder for Eastern Garment Encoding

    Fine-tuned to capture distinctive features of Eastern clothing:
    - Complex textile patterns (ikat, batik, embroidery)
    - Draping characteristics (saree pleats, kimono wrapping)
    - Rich textures (silk, brocade, embellishments)
    - Color palettes typical of Eastern fashion
    - Intricate border and motif designs

    Encodes garments into 512-dimensional latent space
    """

    def __init__(self, latent_dim=512, input_channels=3):
        super().__init__()
        self.latent_dim = latent_dim
        self.input_channels = input_channels

        # Encoder
        self.encoder = nn.Sequential(
            # Input: [B, 3, 384, 512]
            nn.Conv2d(input_channels, 64, kernel_size=4, stride=2, padding=1),  # [B, 64, 192, 256]
            nn.BatchNorm2d(64),
            nn.LeakyReLU(0.2, inplace=True),

            nn.Conv2d(64, 128, kernel_size=4, stride=2, padding=1),  # [B, 128, 96, 128]
            nn.BatchNorm2d(128),
            nn.LeakyReLU(0.2, inplace=True),

            nn.Conv2d(128, 256, kernel_size=4, stride=2, padding=1),  # [B, 256, 48, 64]
            nn.BatchNorm2d(256),
            nn.LeakyReLU(0.2, inplace=True),

            nn.Conv2d(256, 512, kernel_size=4, stride=2, padding=1),  # [B, 512, 24, 32]
            nn.BatchNorm2d(512),
            nn.LeakyReLU(0.2, inplace=True),

            nn.Conv2d(512, 512, kernel_size=4, stride=2, padding=1),  # [B, 512, 12, 16]
            nn.BatchNorm2d(512),
            nn.LeakyReLU(0.2, inplace=True),
        )

        # Latent space parameters
        self.fc_mu = nn.Linear(512 * 12 * 16, latent_dim)
        self.fc_logvar = nn.Linear(512 * 12 * 16, latent_dim)

        # Decoder
        self.fc_decode = nn.Linear(latent_dim, 512 * 12 * 16)

        self.decoder = nn.Sequential(
            nn.ConvTranspose2d(512, 512, kernel_size=4, stride=2, padding=1),  # [B, 512, 24, 32]
            nn.BatchNorm2d(512),
            nn.ReLU(inplace=True),

            nn.ConvTranspose2d(512, 256, kernel_size=4, stride=2, padding=1),  # [B, 256, 48, 64]
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),

            nn.ConvTranspose2d(256, 128, kernel_size=4, stride=2, padding=1),  # [B, 128, 96, 128]
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),

            nn.ConvTranspose2d(128, 64, kernel_size=4, stride=2, padding=1),  # [B, 64, 192, 256]
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),

            nn.ConvTranspose2d(64, input_channels, kernel_size=4, stride=2, padding=1),  # [B, 3, 384, 512]
            nn.Tanh()
        )

    def encode(self, x):
        """
        Encode garment image to latent distribution
        Args:
            x: Garment image [B, 3, H, W]
        Returns:
            mu, logvar: Latent distribution parameters
        """
        h = self.encoder(x)
        h = h.view(h.size(0), -1)
        mu = self.fc_mu(h)
        logvar = self.fc_logvar(h)
        return mu, logvar

    def reparameterize(self, mu, logvar):
        """
        Reparameterization trick
        Args:
            mu: Mean of latent distribution
            logvar: Log variance of latent distribution
        Returns:
            Sampled latent vector
        """
        std = torch.exp(0.5 * logvar)
        eps = torch.randn_like(std)
        return mu + eps * std

    def decode(self, z):
        """
        Decode latent vector to garment image
        Args:
            z: Latent vector [B, latent_dim]
        Returns:
            Reconstructed garment image [B, 3, H, W]
        """
        h = self.fc_decode(z)
        h = h.view(h.size(0), 512, 12, 16)
        return self.decoder(h)

    def forward(self, x):
        """
        Forward pass (encode-decode)
        Args:
            x: Garment image [B, 3, H, W]
        Returns:
            recon: Reconstructed image, mu, logvar, z
        """
        mu, logvar = self.encode(x)
        z = self.reparameterize(mu, logvar)
        recon = self.decode(z)
        return recon, mu, logvar, z

    def extract_features(self, x):
        """
        Extract garment features (latent encoding)
        Args:
            x: Garment image [B, 3, H, W]
        Returns:
            Latent feature vector [B, latent_dim]
        """
        with torch.no_grad():
            mu, _ = self.encode(x)
        return mu

    def generate_from_latent(self, z):
        """
        Generate garment from latent vector
        Args:
            z: Latent vector [B, latent_dim]
        Returns:
            Generated garment image [B, 3, H, W]
        """
        with torch.no_grad():
            return self.decode(z)
