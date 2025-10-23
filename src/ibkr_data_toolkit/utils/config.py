"""
Configuration utilities for IBKR Data Toolkit
"""

import yaml
import os
from typing import Dict, Any


def load_config(config_path: str = None) -> Dict[str, Any]:
    """
    Load configuration from YAML file

    Args:
        config_path: Path to config file. If None, uses default config.yaml

    Returns:
        Configuration dictionary
    """
    if config_path is None:
        # Default to config/config.yaml relative to project root
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir)))
        config_path = os.path.join(project_root, 'config', 'config.yaml')

    if not os.path.exists(config_path):
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

    with open(config_path, 'r') as file:
        config = yaml.safe_load(file)

    return config


def get_ibkr_config(config: Dict[str, Any] = None) -> Dict[str, Any]:
    """Get IBKR connection configuration"""
    if config is None:
        config = load_config()

    return config.get('ibkr', {})


def get_data_cleaning_config(config: Dict[str, Any] = None) -> Dict[str, Any]:
    """Get data cleaning configuration"""
    if config is None:
        config = load_config()

    return config.get('data_cleaning', {})


def get_file_paths(config: Dict[str, Any] = None) -> Dict[str, str]:
    """Get configured file paths"""
    if config is None:
        config = load_config()

    return config.get('files', {})