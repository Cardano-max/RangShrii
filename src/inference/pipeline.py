"""
Simplified Pipeline Wrapper
Easy-to-use interface for VTON operations
"""

import logging
from typing import Union, Dict
import numpy as np

from .vton_engine import VTONEngine

logger = logging.getLogger(__name__)


class VTONPipeline:
    """
    Simplified VTON Pipeline
    High-level interface for virtual try-on operations
    """

    def __init__(self, device: str = 'cpu'):
        """
        Initialize pipeline
        Args:
            device: 'cuda' or 'cpu'
        """
        self.engine = VTONEngine(device=device)
        logger.info("VTON Pipeline ready")

    def try_on(
        self,
        person_image: Union[str, np.ndarray],
        garment_image: Union[str, np.ndarray],
        quality: str = 'high'
    ) -> Dict[str, any]:
        """
        Perform virtual try-on
        Args:
            person_image: Person image (path or array)
            garment_image: Garment image (path or array)
            quality: 'fast', 'balanced', or 'high'
        Returns:
            Results dictionary with try-on image
        """
        # Set parameters based on quality
        quality_settings = {
            'fast': {'num_steps': 20, 'use_refinement': False},
            'balanced': {'num_steps': 35, 'use_refinement': True},
            'high': {'num_steps': 50, 'use_refinement': True}
        }

        settings = quality_settings.get(quality, quality_settings['balanced'])

        logger.info(f"Running try-on with quality: {quality}")

        # Run pipeline
        results = self.engine.run_complete_pipeline(
            person_image=person_image,
            garment_image=garment_image,
            **settings
        )

        return results

    def classify_garment(self, garment_image: Union[str, np.ndarray]) -> Dict[str, any]:
        """
        Classify garment type only
        Args:
            garment_image: Garment image
        Returns:
            Classification results
        """
        garment_data = self.engine.process_garment_image(garment_image)

        return {
            'garment_type': garment_data['garment_type'],
            'probabilities': garment_data['garment_probs'],
            'features': garment_data['garment_info']
        }

    def extract_pose(self, person_image: Union[str, np.ndarray]) -> Dict[str, any]:
        """
        Extract pose from person image
        Args:
            person_image: Person image
        Returns:
            Pose data
        """
        person_data = self.engine.process_person_image(person_image)

        # Convert pose heatmaps to keypoints
        pose_heatmaps = person_data['pose'].cpu().numpy()[0]
        keypoints, confidence = self.engine.pose_processor.heatmaps_to_keypoints(pose_heatmaps)

        return {
            'keypoints': keypoints,
            'confidence': confidence,
            'pose_info': self.engine.pose_processor.get_pose_info(keypoints)
        }

    def batch_try_on(
        self,
        person_image: Union[str, np.ndarray],
        garment_images: list,
        quality: str = 'balanced'
    ) -> list:
        """
        Try on multiple garments on same person
        Args:
            person_image: Person image
            garment_images: List of garment images
            quality: Quality setting
        Returns:
            List of results
        """
        logger.info(f"Processing batch of {len(garment_images)} garments...")

        # Process person once
        person_data = self.engine.process_person_image(person_image)

        results = []
        for i, garment_img in enumerate(garment_images):
            logger.info(f"Processing garment {i+1}/{len(garment_images)}")

            garment_data = self.engine.process_garment_image(garment_img)

            quality_settings = {
                'fast': {'num_steps': 20, 'use_refinement': False},
                'balanced': {'num_steps': 35, 'use_refinement': True},
                'high': {'num_steps': 50, 'use_refinement': True}
            }
            settings = quality_settings.get(quality, quality_settings['balanced'])

            tryon_result = self.engine.synthesize_tryon(
                person_data,
                garment_data,
                **settings
            )

            results.append({
                'tryon_image': tryon_result,
                'garment_type': garment_data['garment_type'],
                'garment_index': i
            })

        logger.info("Batch processing complete")
        return results
