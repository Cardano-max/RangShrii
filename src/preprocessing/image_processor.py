"""
Image Preprocessing Module
Handles image loading, resizing, normalization, and augmentation
"""

import cv2
import numpy as np
import torch
from PIL import Image
from typing import Union, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class ImageProcessor:
    """
    Image preprocessing for VTON pipeline
    Optimized for Eastern clothing characteristics
    """

    def __init__(self, target_size: Tuple[int, int] = (512, 384)):
        """
        Args:
            target_size: Target image size (height, width)
        """
        self.target_size = target_size
        self.mean = np.array([0.485, 0.456, 0.406])
        self.std = np.array([0.229, 0.224, 0.225])

    def load_image(self, image_path: str) -> np.ndarray:
        """
        Load image from file
        Args:
            image_path: Path to image file
        Returns:
            Image as numpy array [H, W, 3] in RGB
        """
        try:
            # Load with PIL for better format support
            img = Image.open(image_path).convert('RGB')
            img = np.array(img)
            logger.info(f"Loaded image: {image_path}, shape: {img.shape}")
            return img
        except Exception as e:
            logger.error(f"Failed to load image {image_path}: {str(e)}")
            raise

    def load_from_bytes(self, image_bytes: bytes) -> np.ndarray:
        """
        Load image from bytes
        Args:
            image_bytes: Image data as bytes
        Returns:
            Image as numpy array [H, W, 3] in RGB
        """
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
            img = np.array(img)
            return img
        except Exception as e:
            logger.error(f"Failed to load image from bytes: {str(e)}")
            raise

    def resize(self, image: np.ndarray, size: Optional[Tuple[int, int]] = None) -> np.ndarray:
        """
        Resize image while maintaining aspect ratio with padding
        Args:
            image: Input image [H, W, 3]
            size: Target size (height, width), uses self.target_size if None
        Returns:
            Resized and padded image
        """
        if size is None:
            size = self.target_size

        target_h, target_w = size
        h, w = image.shape[:2]

        # Calculate scaling factor
        scale = min(target_w / w, target_h / h)
        new_w = int(w * scale)
        new_h = int(h * scale)

        # Resize
        resized = cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_LINEAR)

        # Create padded image
        padded = np.zeros((target_h, target_w, 3), dtype=image.dtype)

        # Center the resized image
        y_offset = (target_h - new_h) // 2
        x_offset = (target_w - new_w) // 2
        padded[y_offset:y_offset+new_h, x_offset:x_offset+new_w] = resized

        return padded

    def normalize(self, image: np.ndarray) -> np.ndarray:
        """
        Normalize image using ImageNet statistics
        Args:
            image: Input image [H, W, 3] in range [0, 255]
        Returns:
            Normalized image [H, W, 3]
        """
        # Convert to float and scale to [0, 1]
        image = image.astype(np.float32) / 255.0

        # Normalize
        normalized = (image - self.mean) / self.std

        return normalized

    def denormalize(self, image: np.ndarray) -> np.ndarray:
        """
        Denormalize image back to [0, 255]
        Args:
            image: Normalized image [H, W, 3]
        Returns:
            Denormalized image [H, W, 3] in range [0, 255]
        """
        denorm = (image * self.std) + self.mean
        denorm = np.clip(denorm * 255.0, 0, 255).astype(np.uint8)
        return denorm

    def to_tensor(self, image: np.ndarray) -> torch.Tensor:
        """
        Convert numpy image to PyTorch tensor
        Args:
            image: Image [H, W, 3]
        Returns:
            Tensor [1, 3, H, W]
        """
        # Transpose to [3, H, W]
        tensor = torch.from_numpy(image.transpose(2, 0, 1))
        # Add batch dimension
        tensor = tensor.unsqueeze(0)
        return tensor.float()

    def from_tensor(self, tensor: torch.Tensor) -> np.ndarray:
        """
        Convert PyTorch tensor to numpy image
        Args:
            tensor: Tensor [B, 3, H, W] or [3, H, W]
        Returns:
            Image [H, W, 3]
        """
        # Remove batch dimension if present
        if tensor.ndim == 4:
            tensor = tensor.squeeze(0)

        # Move to CPU and convert to numpy
        image = tensor.cpu().numpy()

        # Transpose to [H, W, 3]
        image = image.transpose(1, 2, 0)

        return image

    def preprocess(self, image: Union[str, np.ndarray]) -> torch.Tensor:
        """
        Complete preprocessing pipeline
        Args:
            image: Image path or numpy array
        Returns:
            Preprocessed tensor [1, 3, H, W]
        """
        # Load if path
        if isinstance(image, str):
            image = self.load_image(image)

        # Resize
        image = self.resize(image)

        # Normalize
        image = self.normalize(image)

        # Convert to tensor
        tensor = self.to_tensor(image)

        return tensor

    def postprocess(self, tensor: torch.Tensor) -> np.ndarray:
        """
        Convert model output back to displayable image
        Args:
            tensor: Model output tensor [B, 3, H, W] in range [-1, 1] or normalized
        Returns:
            Image [H, W, 3] in range [0, 255]
        """
        # Convert to numpy
        image = self.from_tensor(tensor)

        # Handle different value ranges
        if image.min() >= -1.0 and image.max() <= 1.0:
            # Range [-1, 1] -> [0, 255]
            image = ((image + 1) / 2 * 255).astype(np.uint8)
        elif image.min() >= 0.0 and image.max() <= 1.0:
            # Range [0, 1] -> [0, 255]
            image = (image * 255).astype(np.uint8)
        else:
            # Assume normalized, denormalize
            image = self.denormalize(image)

        return image

    def augment(self, image: np.ndarray, augment_params: Optional[dict] = None) -> np.ndarray:
        """
        Apply data augmentation (for training scenarios)
        Args:
            image: Input image [H, W, 3]
            augment_params: Augmentation parameters
        Returns:
            Augmented image
        """
        if augment_params is None:
            return image

        aug_image = image.copy()

        # Brightness adjustment
        if 'brightness' in augment_params:
            factor = augment_params['brightness']
            aug_image = np.clip(aug_image * factor, 0, 255).astype(np.uint8)

        # Contrast adjustment
        if 'contrast' in augment_params:
            factor = augment_params['contrast']
            mean = aug_image.mean()
            aug_image = np.clip((aug_image - mean) * factor + mean, 0, 255).astype(np.uint8)

        # Horizontal flip
        if augment_params.get('hflip', False):
            aug_image = cv2.flip(aug_image, 1)

        return aug_image

    def create_mask(self, image: np.ndarray, threshold: int = 10) -> np.ndarray:
        """
        Create binary mask from image (for garment extraction)
        Args:
            image: Input image [H, W, 3]
            threshold: Threshold for background detection
        Returns:
            Binary mask [H, W]
        """
        # Simple background removal (assuming white/light background)
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        _, mask = cv2.threshold(gray, threshold, 255, cv2.THRESH_BINARY_INV)
        return mask

    def apply_mask(self, image: np.ndarray, mask: np.ndarray) -> np.ndarray:
        """
        Apply mask to image
        Args:
            image: Input image [H, W, 3]
            mask: Binary mask [H, W]
        Returns:
            Masked image [H, W, 3]
        """
        if mask.ndim == 2:
            mask = mask[:, :, np.newaxis]
        masked = image * (mask / 255.0)
        return masked.astype(np.uint8)
