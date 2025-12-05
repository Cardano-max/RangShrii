"""
Garment Processing Module
Handles garment-specific preprocessing for Eastern clothing
"""

import cv2
import numpy as np
import torch
import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)


class GarmentProcessor:
    """
    Garment preprocessing specialized for Eastern clothing
    Handles complex garment types like sarees, kimonos, etc.
    """

    def __init__(self):
        self.garment_types = {
            'draped': ['saree', 'dupatta', 'dhoti'],  # Requires drape handling
            'wrapped': ['kimono', 'yukata', 'hanbok'],  # Wrapped garments
            'structured': ['lehenga', 'sherwani', 'cheongsam'],  # Structured fit
            'flowing': ['abaya', 'kaftan', 'ao_dai']  # Flowing garments
        }

    def extract_garment_region(self, image: np.ndarray, mask: Optional[np.ndarray] = None) -> np.ndarray:
        """
        Extract garment region from image
        Args:
            image: Input garment image [H, W, 3]
            mask: Optional pre-computed mask [H, W]
        Returns:
            Extracted garment [H, W, 3]
        """
        if mask is None:
            # Auto-detect garment region
            mask = self._auto_detect_garment(image)

        # Apply mask
        garment = image.copy()
        garment[mask == 0] = 255  # White background

        return garment

    def _auto_detect_garment(self, image: np.ndarray) -> np.ndarray:
        """
        Automatically detect garment region using color and edge detection
        Args:
            image: Input image [H, W, 3]
        Returns:
            Binary mask [H, W]
        """
        # Convert to HSV for better color separation
        hsv = cv2.cvtColor(image, cv2.COLOR_RGB2HSV)

        # Detect background (assuming white or near-white)
        lower_white = np.array([0, 0, 200])
        upper_white = np.array([180, 30, 255])
        bg_mask = cv2.inRange(hsv, lower_white, upper_white)

        # Invert to get garment mask
        garment_mask = cv2.bitwise_not(bg_mask)

        # Morphological operations to clean up
        kernel = np.ones((5, 5), np.uint8)
        garment_mask = cv2.morphologyEx(garment_mask, cv2.MORPH_CLOSE, kernel)
        garment_mask = cv2.morphologyEx(garment_mask, cv2.MORPH_OPEN, kernel)

        return garment_mask

    def detect_garment_features(self, image: np.ndarray) -> Dict[str, any]:
        """
        Detect key features of Eastern garments
        Args:
            image: Garment image [H, W, 3]
        Returns:
            Dictionary of detected features
        """
        features = {}

        # Detect dominant colors
        features['colors'] = self._detect_dominant_colors(image)

        # Detect patterns (embroidery, prints, etc.)
        features['has_pattern'] = self._detect_pattern(image)

        # Detect borders/embellishments
        features['has_border'] = self._detect_border(image)

        # Estimate fabric type from texture
        features['fabric_type'] = self._estimate_fabric_type(image)

        # Detect draping elements
        features['has_drape'] = self._detect_draping_elements(image)

        return features

    def _detect_dominant_colors(self, image: np.ndarray, k: int = 5) -> List[Tuple[int, int, int]]:
        """
        Detect dominant colors using k-means clustering
        Args:
            image: Input image [H, W, 3]
            k: Number of color clusters
        Returns:
            List of dominant colors (RGB tuples)
        """
        # Reshape image to list of pixels
        pixels = image.reshape(-1, 3).astype(np.float32)

        # Remove background (white pixels)
        pixels = pixels[~np.all(pixels > 240, axis=1)]

        if len(pixels) < k:
            return [(128, 128, 128)] * k

        # K-means clustering
        criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 200, 0.2)
        _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 10, cv2.KMEANS_PP_CENTERS)

        # Sort by frequency
        unique, counts = np.unique(labels, return_counts=True)
        sorted_indices = np.argsort(-counts)
        dominant_colors = [tuple(map(int, centers[i])) for i in sorted_indices]

        return dominant_colors

    def _detect_pattern(self, image: np.ndarray) -> bool:
        """
        Detect if garment has patterns/embroidery
        Args:
            image: Garment image [H, W, 3]
        Returns:
            True if pattern detected
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

        # Calculate texture variance
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()

        # High variance indicates patterns
        return variance > 500

    def _detect_border(self, image: np.ndarray) -> bool:
        """
        Detect decorative borders (common in sarees, lehengas)
        Args:
            image: Garment image [H, W, 3]
        Returns:
            True if border detected
        """
        h, w = image.shape[:2]

        # Check edges for different colors/patterns
        border_regions = [
            image[:h//10, :],  # Top
            image[-h//10:, :],  # Bottom
            image[:, :w//10],  # Left
            image[:, -w//10:]  # Right
        ]

        # Calculate color variance in border regions
        border_variances = [region.std() for region in border_regions]

        # High variance indicates decorative borders
        return any(var > 30 for var in border_variances)

    def _estimate_fabric_type(self, image: np.ndarray) -> str:
        """
        Estimate fabric type from texture
        Args:
            image: Garment image [H, W, 3]
        Returns:
            Estimated fabric type
        """
        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)

        # Calculate texture features
        glcm = self._calculate_glcm_features(gray)

        # Simple heuristic classification
        if glcm['contrast'] > 200:
            return 'textured'  # Embroidered, brocade
        elif glcm['homogeneity'] > 0.8:
            return 'smooth'  # Silk, satin
        else:
            return 'cotton'  # Cotton, linen

    def _calculate_glcm_features(self, gray: np.ndarray) -> Dict[str, float]:
        """
        Calculate Gray Level Co-occurrence Matrix features
        Simplified version for texture analysis
        """
        # Calculate simple texture metrics
        contrast = gray.std() ** 2
        homogeneity = 1.0 / (1.0 + contrast / 100.0)

        return {
            'contrast': contrast,
            'homogeneity': homogeneity
        }

    def _detect_draping_elements(self, image: np.ndarray) -> bool:
        """
        Detect if garment has draping elements (pallu, dupatta, etc.)
        Args:
            image: Garment image [H, W, 3]
        Returns:
            True if draping elements detected
        """
        # Detect flowing, irregular edges
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 50, 150)

        # Count edge pixels
        edge_ratio = np.sum(edges > 0) / edges.size

        # High edge ratio with irregular patterns suggests draping
        return edge_ratio > 0.15

    def normalize_garment(self, image: np.ndarray) -> np.ndarray:
        """
        Normalize garment for consistent processing
        Args:
            image: Garment image [H, W, 3]
        Returns:
            Normalized garment image
        """
        # Center the garment
        mask = self._auto_detect_garment(image)

        # Find bounding box
        coords = np.column_stack(np.where(mask > 0))
        if len(coords) == 0:
            return image

        y_min, x_min = coords.min(axis=0)
        y_max, x_max = coords.max(axis=0)

        # Crop to bounding box with padding
        padding = 20
        y_min = max(0, y_min - padding)
        x_min = max(0, x_min - padding)
        y_max = min(image.shape[0], y_max + padding)
        x_max = min(image.shape[1], x_max + padding)

        cropped = image[y_min:y_max, x_min:x_max]

        return cropped

    def prepare_for_tryon(self, garment_image: np.ndarray, target_size: Tuple[int, int] = (512, 384)) -> torch.Tensor:
        """
        Prepare garment for try-on synthesis
        Args:
            garment_image: Input garment [H, W, 3]
            target_size: Target size (height, width)
        Returns:
            Prepared garment tensor [1, 3, H, W]
        """
        # Extract garment region
        garment = self.extract_garment_region(garment_image)

        # Normalize
        garment = self.normalize_garment(garment)

        # Resize to target size
        garment = cv2.resize(garment, (target_size[1], target_size[0]), interpolation=cv2.INTER_LINEAR)

        # Normalize to [-1, 1]
        garment = garment.astype(np.float32) / 255.0
        garment = (garment - 0.5) / 0.5

        # Convert to tensor
        garment_tensor = torch.from_numpy(garment.transpose(2, 0, 1)).unsqueeze(0).float()

        return garment_tensor
