"""
Main Application Entry Point
Eastern-Clothing VTON System
"""

import argparse
import logging
from src.utils.logger import setup_logger
from src.api.rest_api import create_app

logger = setup_logger('eastern_vton')


def main():
    """Main application entry point"""
    parser = argparse.ArgumentParser(description='Eastern-Clothing Virtual Try-On System')

    parser.add_argument(
        '--device',
        type=str,
        default='cpu',
        choices=['cpu', 'cuda'],
        help='Device to use for inference (cpu or cuda)'
    )

    parser.add_argument(
        '--host',
        type=str,
        default='0.0.0.0',
        help='Host address to bind'
    )

    parser.add_argument(
        '--port',
        type=int,
        default=5000,
        help='Port to bind'
    )

    parser.add_argument(
        '--debug',
        action='store_true',
        help='Enable debug mode'
    )

    args = parser.parse_args()

    logger.info("=" * 70)
    logger.info("Eastern-Clothing Virtual Try-On System")
    logger.info("=" * 70)
    logger.info(f"Device: {args.device}")
    logger.info(f"Host: {args.host}")
    logger.info(f"Port: {args.port}")
    logger.info(f"Debug: {args.debug}")
    logger.info("=" * 70)

    # Create Flask app
    app = create_app(device=args.device)

    # Run server
    logger.info("Starting server...")
    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug
    )


if __name__ == '__main__':
    main()
