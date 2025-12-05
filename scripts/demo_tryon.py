"""
Demo Script: Virtual Try-On
Demonstrates the complete VTON pipeline
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import cv2
import numpy as np
from src.inference import VTONPipeline
from src.utils.logger import setup_logger
from src.utils.visualization import Visualizer

logger = setup_logger('demo')


def create_sample_images():
    """Create sample images for demonstration"""
    # Create sample person image (placeholder)
    person_img = np.ones((512, 384, 3), dtype=np.uint8) * 240
    cv2.putText(person_img, "Sample Person", (100, 256),
                cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 0, 0), 2)

    # Create sample garment image (placeholder)
    garment_img = np.ones((512, 384, 3), dtype=np.uint8) * 200
    cv2.rectangle(garment_img, (100, 100), (284, 412), (150, 50, 200), -1)
    cv2.putText(garment_img, "Sample Garment", (80, 256),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)

    return person_img, garment_img


def main():
    """Main demo function"""
    logger.info("=" * 70)
    logger.info("Eastern-Clothing VTON Demo")
    logger.info("=" * 70)

    # Initialize pipeline
    logger.info("Initializing VTON pipeline...")
    pipeline = VTONPipeline(device='cpu')

    # Create sample images
    logger.info("Creating sample images...")
    person_img, garment_img = create_sample_images()

    # Save sample images
    os.makedirs('data/samples/person_images', exist_ok=True)
    os.makedirs('data/samples/garments', exist_ok=True)
    cv2.imwrite('data/samples/person_images/sample_person.jpg', person_img)
    cv2.imwrite('data/samples/garments/sample_garment.jpg', garment_img)

    logger.info("\nDemo Options:")
    logger.info("1. Full Virtual Try-On")
    logger.info("2. Garment Classification Only")
    logger.info("3. Pose Extraction Only")

    choice = input("\nSelect option (1-3): ").strip()

    if choice == '1':
        # Full try-on
        logger.info("\n--- Running Full Virtual Try-On ---")
        results = pipeline.try_on(
            person_image=person_img,
            garment_image=garment_img,
            quality='balanced'
        )

        logger.info(f"✓ Try-on complete!")
        logger.info(f"  Garment Type: {results['garment_type']}")
        logger.info(f"  Garment Info: {results.get('garment_info', {})}")

        # Create visualization
        comparison = Visualizer.create_comparison(
            [person_img, garment_img, results['tryon_image']],
            ['Person', 'Garment', 'Try-On Result']
        )

        # Save result
        output_path = 'data/outputs/demo_tryon_result.jpg'
        os.makedirs('data/outputs', exist_ok=True)
        cv2.imwrite(output_path, cv2.cvtColor(comparison, cv2.COLOR_RGB2BGR))
        logger.info(f"\n✓ Result saved to: {output_path}")

    elif choice == '2':
        # Classification only
        logger.info("\n--- Running Garment Classification ---")
        results = pipeline.classify_garment(garment_img)

        logger.info(f"✓ Classification complete!")
        logger.info(f"  Garment Type: {results['garment_type']}")
        logger.info(f"  Top Probabilities:")
        sorted_probs = sorted(results['probabilities'].items(), key=lambda x: x[1], reverse=True)
        for name, prob in sorted_probs[:5]:
            logger.info(f"    - {name}: {prob:.2%}")

    elif choice == '3':
        # Pose extraction only
        logger.info("\n--- Running Pose Extraction ---")
        results = pipeline.extract_pose(person_img)

        logger.info(f"✓ Pose extraction complete!")
        logger.info(f"  Pose Info: {results['pose_info']}")

        # Visualize pose
        pose_img = Visualizer.draw_pose_skeleton(
            person_img,
            results['keypoints'],
            results['confidence']
        )

        output_path = 'data/outputs/demo_pose_result.jpg'
        os.makedirs('data/outputs', exist_ok=True)
        cv2.imwrite(output_path, pose_img)
        logger.info(f"\n✓ Result saved to: {output_path}")

    else:
        logger.info("Invalid option")

    logger.info("\n" + "=" * 70)
    logger.info("Demo Complete!")
    logger.info("=" * 70)


if __name__ == '__main__':
    main()
