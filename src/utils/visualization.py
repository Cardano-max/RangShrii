"""
Visualization Utilities
Tools for visualizing VTON results
"""

import cv2
import numpy as np
import matplotlib.pyplot as plt
from typing import List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class Visualizer:
    """Visualization tools for VTON system"""

    @staticmethod
    def create_comparison(
        images: List[np.ndarray],
        titles: List[str],
        figsize: Tuple[int, int] = (15, 5)
    ) -> np.ndarray:
        """
        Create side-by-side comparison of images
        Args:
            images: List of images [H, W, 3]
            titles: List of titles for each image
            figsize: Figure size
        Returns:
            Combined visualization image
        """
        n_images = len(images)

        fig, axes = plt.subplots(1, n_images, figsize=figsize)

        if n_images == 1:
            axes = [axes]

        for ax, img, title in zip(axes, images, titles):
            ax.imshow(img)
            ax.set_title(title, fontsize=12, fontweight='bold')
            ax.axis('off')

        plt.tight_layout()

        # Convert matplotlib figure to numpy array
        fig.canvas.draw()
        img_array = np.frombuffer(fig.canvas.tostring_rgb(), dtype=np.uint8)
        img_array = img_array.reshape(fig.canvas.get_width_height()[::-1] + (3,))

        plt.close(fig)

        return img_array

    @staticmethod
    def draw_pose_skeleton(
        image: np.ndarray,
        keypoints: np.ndarray,
        confidence: Optional[np.ndarray] = None,
        threshold: float = 0.3
    ) -> np.ndarray:
        """
        Draw pose skeleton on image
        Args:
            image: Input image [H, W, 3]
            keypoints: Keypoint coordinates [num_keypoints, 2]
            confidence: Confidence scores [num_keypoints]
            threshold: Confidence threshold
        Returns:
            Image with pose skeleton
        """
        canvas = image.copy()

        if confidence is None:
            confidence = np.ones(len(keypoints))

        # Pose connections
        connections = [
            (0, 1), (0, 2),  # Nose to eyes
            (1, 3), (2, 4),  # Eyes to ears
            (0, 17),  # Nose to neck
            (17, 5), (17, 6),  # Neck to shoulders
            (5, 7), (7, 9),  # Left arm
            (6, 8), (8, 10),  # Right arm
            (17, 11), (17, 12),  # Neck to hips
            (11, 13), (13, 15),  # Left leg
            (12, 14), (14, 16)  # Right leg
        ]

        # Draw connections
        for idx1, idx2 in connections:
            if idx1 >= len(keypoints) or idx2 >= len(keypoints):
                continue

            if confidence[idx1] < threshold or confidence[idx2] < threshold:
                continue

            pt1 = tuple(map(int, keypoints[idx1]))
            pt2 = tuple(map(int, keypoints[idx2]))

            if pt1[0] < 0 or pt1[1] < 0 or pt2[0] < 0 or pt2[1] < 0:
                continue

            cv2.line(canvas, pt1, pt2, (0, 255, 0), 2)

        # Draw keypoints
        for i, (x, y) in enumerate(keypoints):
            if confidence[i] < threshold or x < 0 or y < 0:
                continue

            cv2.circle(canvas, (int(x), int(y)), 4, (255, 0, 0), -1)

        return canvas

    @staticmethod
    def create_segmentation_overlay(
        image: np.ndarray,
        segmentation: np.ndarray,
        alpha: float = 0.5
    ) -> np.ndarray:
        """
        Create segmentation overlay on image
        Args:
            image: Input image [H, W, 3]
            segmentation: Segmentation mask [H, W] or [H, W, C]
            alpha: Overlay transparency
        Returns:
            Image with segmentation overlay
        """
        if segmentation.ndim == 3:
            # Multi-class segmentation
            seg_colored = Visualizer._colorize_segmentation(segmentation)
        else:
            # Binary segmentation
            seg_colored = np.stack([segmentation] * 3, axis=-1)

        # Resize if needed
        if seg_colored.shape[:2] != image.shape[:2]:
            seg_colored = cv2.resize(seg_colored, (image.shape[1], image.shape[0]))

        # Blend
        overlay = cv2.addWeighted(image, 1 - alpha, seg_colored, alpha, 0)

        return overlay.astype(np.uint8)

    @staticmethod
    def _colorize_segmentation(segmentation: np.ndarray) -> np.ndarray:
        """
        Colorize multi-class segmentation
        Args:
            segmentation: Segmentation logits [H, W, C]
        Returns:
            Colored segmentation [H, W, 3]
        """
        # Get class predictions
        seg_class = np.argmax(segmentation, axis=-1)

        # Color map
        colors = [
            [0, 0, 0],        # 0: Background
            [255, 200, 200],  # 1: Head
            [200, 255, 200],  # 2: Torso
            [200, 200, 255],  # 3: Arms
            [255, 255, 200],  # 4: Legs
            [255, 150, 150],  # 5: Garment upper
            [150, 255, 150],  # 6: Garment lower
            [150, 150, 255],  # 7: Drape
            [255, 200, 150],  # 8: Embellishments
            [200, 150, 255],  # 9: Collar
            [150, 255, 200],  # 10: Sleeves
            [255, 150, 200],  # 11: Hem
            [200, 255, 150],  # 12: Accessories
            [150, 200, 255],  # 13: Jewelry
            [128, 128, 128]   # 14: Other
        ]

        colored = np.zeros((*seg_class.shape, 3), dtype=np.uint8)

        for i, color in enumerate(colors):
            if i < len(colors):
                colored[seg_class == i] = color

        return colored

    @staticmethod
    def create_grid(
        images: List[np.ndarray],
        rows: int,
        cols: int,
        padding: int = 10
    ) -> np.ndarray:
        """
        Create grid of images
        Args:
            images: List of images [H, W, 3]
            rows: Number of rows
            cols: Number of columns
            padding: Padding between images
        Returns:
            Grid image
        """
        if not images:
            return np.zeros((100, 100, 3), dtype=np.uint8)

        # Resize all images to same size
        h, w = images[0].shape[:2]
        resized_images = [cv2.resize(img, (w, h)) for img in images]

        # Create grid
        grid_h = h * rows + padding * (rows - 1)
        grid_w = w * cols + padding * (cols - 1)
        grid = np.ones((grid_h, grid_w, 3), dtype=np.uint8) * 255

        for idx, img in enumerate(resized_images):
            if idx >= rows * cols:
                break

            row = idx // cols
            col = idx % cols

            y1 = row * (h + padding)
            x1 = col * (w + padding)

            grid[y1:y1+h, x1:x1+w] = img

        return grid

    @staticmethod
    def add_text(
        image: np.ndarray,
        text: str,
        position: Tuple[int, int] = (10, 30),
        font_scale: float = 1.0,
        color: Tuple[int, int, int] = (255, 255, 255),
        thickness: int = 2
    ) -> np.ndarray:
        """
        Add text to image
        Args:
            image: Input image
            text: Text to add
            position: Text position (x, y)
            font_scale: Font scale
            color: Text color (B, G, R)
            thickness: Text thickness
        Returns:
            Image with text
        """
        img_with_text = image.copy()

        # Add black background for better readability
        (text_width, text_height), _ = cv2.getTextSize(
            text,
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            thickness
        )

        cv2.rectangle(
            img_with_text,
            (position[0] - 5, position[1] - text_height - 5),
            (position[0] + text_width + 5, position[1] + 5),
            (0, 0, 0),
            -1
        )

        cv2.putText(
            img_with_text,
            text,
            position,
            cv2.FONT_HERSHEY_SIMPLEX,
            font_scale,
            color,
            thickness,
            cv2.LINE_AA
        )

        return img_with_text

    @staticmethod
    def save_visualization(image: np.ndarray, output_path: str):
        """
        Save visualization image
        Args:
            image: Image to save
            output_path: Output file path
        """
        try:
            # Convert RGB to BGR for OpenCV
            if image.shape[-1] == 3:
                image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            cv2.imwrite(output_path, image)
            logger.info(f"Saved visualization to {output_path}")
        except Exception as e:
            logger.error(f"Error saving visualization: {str(e)}")
