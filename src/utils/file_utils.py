"""
File Utilities
File operations for VTON system
"""

import os
import json
import yaml
from pathlib import Path
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)


class FileUtils:
    """Utility class for file operations"""

    @staticmethod
    def ensure_dir(path: str):
        """Create directory if it doesn't exist"""
        Path(path).mkdir(parents=True, exist_ok=True)

    @staticmethod
    def load_json(file_path: str) -> Dict[str, Any]:
        """Load JSON file"""
        try:
            with open(file_path, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading JSON from {file_path}: {str(e)}")
            return {}

    @staticmethod
    def save_json(data: Dict[str, Any], file_path: str, indent: int = 2):
        """Save data to JSON file"""
        try:
            FileUtils.ensure_dir(os.path.dirname(file_path))
            with open(file_path, 'w') as f:
                json.dump(data, f, indent=indent)
            logger.info(f"Saved JSON to {file_path}")
        except Exception as e:
            logger.error(f"Error saving JSON to {file_path}: {str(e)}")

    @staticmethod
    def load_yaml(file_path: str) -> Dict[str, Any]:
        """Load YAML file"""
        try:
            with open(file_path, 'r') as f:
                return yaml.safe_load(f)
        except Exception as e:
            logger.error(f"Error loading YAML from {file_path}: {str(e)}")
            return {}

    @staticmethod
    def save_yaml(data: Dict[str, Any], file_path: str):
        """Save data to YAML file"""
        try:
            FileUtils.ensure_dir(os.path.dirname(file_path))
            with open(file_path, 'w') as f:
                yaml.dump(data, f, default_flow_style=False)
            logger.info(f"Saved YAML to {file_path}")
        except Exception as e:
            logger.error(f"Error saving YAML to {file_path}: {str(e)}")

    @staticmethod
    def list_files(directory: str, extension: str = None) -> List[str]:
        """
        List files in directory
        Args:
            directory: Directory path
            extension: File extension filter (e.g., '.jpg')
        Returns:
            List of file paths
        """
        try:
            path = Path(directory)
            if not path.exists():
                return []

            if extension:
                files = list(path.glob(f'*{extension}'))
            else:
                files = [f for f in path.iterdir() if f.is_file()]

            return [str(f) for f in sorted(files)]
        except Exception as e:
            logger.error(f"Error listing files in {directory}: {str(e)}")
            return []

    @staticmethod
    def get_file_size(file_path: str) -> int:
        """Get file size in bytes"""
        try:
            return os.path.getsize(file_path)
        except Exception as e:
            logger.error(f"Error getting file size for {file_path}: {str(e)}")
            return 0

    @staticmethod
    def file_exists(file_path: str) -> bool:
        """Check if file exists"""
        return os.path.isfile(file_path)

    @staticmethod
    def create_output_path(base_dir: str, prefix: str, extension: str = '.png') -> str:
        """
        Create unique output file path
        Args:
            base_dir: Base directory
            prefix: File prefix
            extension: File extension
        Returns:
            Unique file path
        """
        FileUtils.ensure_dir(base_dir)
        import time
        timestamp = int(time.time() * 1000)
        filename = f"{prefix}_{timestamp}{extension}"
        return os.path.join(base_dir, filename)
