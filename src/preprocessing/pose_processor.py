"""
Pose Processing Module
Handles pose-related preprocessing and visualization
"""

import cv2
import numpy as np
import torch
import logging
from typing import List, Tuple, Optional, Dict

logger = logging.getLogger(__name__)


class PoseProcessor:
    """
    Pose preprocessing for VTON pipeline
    Handles pose keypoints and heatmap generation
    """

    # Pose connections for visualization
    POSE_PAIRS = [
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

    # Keypoint names
    KEYPOINT_NAMES = [
        'nose', 'left_eye', 'right_eye', 'left_ear', 'right_ear',
        'left_shoulder', 'right_shoulder', 'left_elbow', 'right_elbow',
        'left_wrist', 'right_wrist', 'left_hip', 'right_hip',
        'left_knee', 'right_knee', 'left_ankle', 'right_ankle', 'neck'
    ]

    def __init__(self, num_keypoints: int = 18):
        self.num_keypoints = num_keypoints

    def keypoints_to_heatmaps(
        self,
        keypoints: np.ndarray,
        image_size: Tuple[int, int],
        sigma: float = 2.0
    ) -> np.ndarray:
        """
        Convert keypoint coordinates to heatmaps
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2] in pixels
            image_size: Target image size (height, width)
            sigma: Gaussian sigma for heatmap generation
        Returns:
            Heatmaps [num_keypoints, H, W]
        """
        h, w = image_size
        heatmaps = np.zeros((self.num_keypoints, h, w), dtype=np.float32)

        # Create coordinate grids
        x = np.arange(0, w, 1, np.float32)
        y = np.arange(0, h, 1, np.float32)
        y_grid, x_grid = np.meshgrid(y, x, indexing='ij')

        for i, (kx, ky) in enumerate(keypoints):
            if kx < 0 or ky < 0:  # Invalid keypoint
                continue

            # Generate Gaussian heatmap
            heatmap = np.exp(-((x_grid - kx) ** 2 + (y_grid - ky) ** 2) / (2 * sigma ** 2))
            heatmaps[i] = heatmap

        return heatmaps

    def heatmaps_to_keypoints(
        self,
        heatmaps: np.ndarray,
        threshold: float = 0.1
    ) -> Tuple[np.ndarray, np.ndarray]:
        """
        Extract keypoint coordinates from heatmaps
        Args:
            heatmaps: Heatmaps [num_keypoints, H, W]
            threshold: Confidence threshold
        Returns:
            keypoints: [num_keypoints, 2], confidence: [num_keypoints]
        """
        num_keypoints, h, w = heatmaps.shape
        keypoints = np.zeros((num_keypoints, 2), dtype=np.float32)
        confidence = np.zeros(num_keypoints, dtype=np.float32)

        for i in range(num_keypoints):
            heatmap = heatmaps[i]
            max_val = heatmap.max()

            if max_val < threshold:
                keypoints[i] = [-1, -1]
                confidence[i] = 0.0
                continue

            # Find maximum location
            max_loc = np.unravel_index(heatmap.argmax(), heatmap.shape)
            keypoints[i] = [max_loc[1], max_loc[0]]  # (x, y)
            confidence[i] = max_val

        return keypoints, confidence

    def draw_pose(
        self,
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
            confidence: Keypoint confidence scores [num_keypoints]
            threshold: Confidence threshold for drawing
        Returns:
            Image with pose drawn
        """
        canvas = image.copy()

        if confidence is None:
            confidence = np.ones(len(keypoints))

        # Draw connections
        for pair in self.POSE_PAIRS:
            idx1, idx2 = pair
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
        for i, (kx, ky) in enumerate(keypoints):
            if confidence[i] < threshold or kx < 0 or ky < 0:
                continue

            cv2.circle(canvas, (int(kx), int(ky)), 4, (0, 0, 255), -1)

        return canvas

    def normalize_pose(
        self,
        keypoints: np.ndarray,
        image_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Normalize keypoint coordinates to [0, 1]
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2] in pixels
            image_size: Image size (height, width)
        Returns:
            Normalized keypoints [num_keypoints, 2]
        """
        h, w = image_size
        normalized = keypoints.copy()
        normalized[:, 0] /= w
        normalized[:, 1] /= h
        return normalized

    def denormalize_pose(
        self,
        keypoints: np.ndarray,
        image_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Denormalize keypoint coordinates from [0, 1] to pixels
        Args:
            keypoints: Normalized keypoints [num_keypoints, 2]
            image_size: Target image size (height, width)
        Returns:
            Keypoint coordinates in pixels
        """
        h, w = image_size
        denormalized = keypoints.copy()
        denormalized[:, 0] *= w
        denormalized[:, 1] *= h
        return denormalized

    def estimate_body_orientation(self, keypoints: np.ndarray) -> str:
        """
        Estimate body orientation (front, side, back)
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2]
        Returns:
            Orientation: 'front', 'side_left', 'side_right', or 'back'
        """
        # Check shoulder visibility
        left_shoulder = keypoints[5]
        right_shoulder = keypoints[6]

        # Check eye visibility
        left_eye = keypoints[1]
        right_eye = keypoints[2]

        # Simple heuristic
        has_left_shoulder = left_shoulder[0] >= 0
        has_right_shoulder = right_shoulder[0] >= 0
        has_left_eye = left_eye[0] >= 0
        has_right_eye = right_eye[0] >= 0

        if has_left_shoulder and has_right_shoulder:
            if has_left_eye and has_right_eye:
                return 'front'
            else:
                return 'back'
        elif has_left_shoulder and not has_right_shoulder:
            return 'side_left'
        elif has_right_shoulder and not has_left_shoulder:
            return 'side_right'
        else:
            return 'unknown'

    def calculate_pose_alignment_score(
        self,
        keypoints: np.ndarray,
        target_pose: Optional[str] = 'front'
    ) -> float:
        """
        Calculate how well pose is aligned for try-on
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2]
            target_pose: Target pose type
        Returns:
            Alignment score [0, 1]
        """
        orientation = self.estimate_body_orientation(keypoints)

        # Check for full body visibility
        key_points_visible = [
            5, 6,  # Shoulders
            11, 12,  # Hips
            7, 8,  # Elbows
            13, 14  # Knees
        ]

        visible_count = sum(1 for i in key_points_visible if keypoints[i][0] >= 0)
        visibility_score = visible_count / len(key_points_visible)

        # Orientation score
        if orientation == target_pose:
            orientation_score = 1.0
        elif 'side' in orientation:
            orientation_score = 0.5
        else:
            orientation_score = 0.3

        # Combined score
        alignment_score = (visibility_score + orientation_score) / 2

        return alignment_score

    def augment_pose(
        self,
        keypoints: np.ndarray,
        image_size: Tuple[int, int],
        scale_range: Tuple[float, float] = (0.9, 1.1),
        shift_range: Tuple[float, float] = (-0.05, 0.05)
    ) -> np.ndarray:
        """
        Augment pose for data augmentation
        Args:
            keypoints: Input keypoints [num_keypoints, 2]
            image_size: Image size (height, width)
            scale_range: Scale factor range
            shift_range: Shift range (relative to image size)
        Returns:
            Augmented keypoints
        """
        h, w = image_size
        augmented = keypoints.copy()

        # Random scale
        scale = np.random.uniform(*scale_range)
        center = np.mean(augmented[augmented[:, 0] >= 0], axis=0)
        augmented = (augmented - center) * scale + center

        # Random shift
        shift_x = np.random.uniform(*shift_range) * w
        shift_y = np.random.uniform(*shift_range) * h
        augmented[:, 0] += shift_x
        augmented[:, 1] += shift_y

        # Clip to image boundaries
        augmented[:, 0] = np.clip(augmented[:, 0], 0, w - 1)
        augmented[:, 1] = np.clip(augmented[:, 1], 0, h - 1)

        return augmented

    def create_pose_map(
        self,
        keypoints: np.ndarray,
        image_size: Tuple[int, int]
    ) -> np.ndarray:
        """
        Create multi-channel pose map for VTON
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2]
            image_size: Target size (height, width)
        Returns:
            Pose map [num_keypoints, H, W]
        """
        heatmaps = self.keypoints_to_heatmaps(keypoints, image_size)
        return heatmaps

    def get_pose_info(self, keypoints: np.ndarray) -> Dict[str, any]:
        """
        Get comprehensive pose information
        Args:
            keypoints: Keypoint coordinates [num_keypoints, 2]
        Returns:
            Dictionary with pose information
        """
        return {
            'orientation': self.estimate_body_orientation(keypoints),
            'alignment_score': self.calculate_pose_alignment_score(keypoints),
            'visible_keypoints': np.sum(keypoints[:, 0] >= 0),
            'total_keypoints': len(keypoints)
        }
