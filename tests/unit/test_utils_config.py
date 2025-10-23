"""
Unit tests for utils.config module
"""

import pytest
import yaml
import os
import tempfile
from unittest.mock import patch, mock_open

from ibkr_data_toolkit.utils.config import load_config, get_ibkr_config, get_data_cleaning_config, get_file_paths


class TestConfigUtils:
    """Test suite for configuration utilities"""

    def test_load_config_with_valid_file(self, temp_directory):
        """Test loading configuration from valid YAML file"""
        # Create test config file
        test_config = {
            'ibkr': {
                'host': '192.168.1.1',
                'port': 4001,
                'client_id': 5
            },
            'data_cleaning': {
                'handle_missing': 'drop',
                'add_features': False
            }
        }

        config_file = os.path.join(temp_directory, 'test_config.yaml')
        with open(config_file, 'w') as f:
            yaml.dump(test_config, f)

        # Load config
        result = load_config(config_file)

        assert result == test_config
        assert result['ibkr']['host'] == '192.168.1.1'
        assert result['ibkr']['port'] == 4001

    def test_load_config_file_not_found(self, temp_directory):
        """Test loading configuration from non-existent file"""
        non_existent_file = os.path.join(temp_directory, 'nonexistent.yaml')

        with pytest.raises(FileNotFoundError):
            load_config(non_existent_file)

    def test_load_config_invalid_yaml(self, temp_directory):
        """Test loading configuration from invalid YAML file"""
        # Create invalid YAML file
        invalid_config_file = os.path.join(temp_directory, 'invalid_config.yaml')
        with open(invalid_config_file, 'w') as f:
            f.write("invalid: yaml: content: [unclosed")

        with pytest.raises(yaml.YAMLError):
            load_config(invalid_config_file)

    def test_load_config_default_path(self):
        """Test loading configuration with default path"""
        # Mock the default config file
        mock_config = {
            'ibkr': {'host': '127.0.0.1'},
            'data_cleaning': {'handle_missing': 'interpolate'}
        }

        with patch('builtins.open', mock_open(read_data=yaml.dump(mock_config))):
            with patch('os.path.exists', return_value=True):
                result = load_config()

                assert result == mock_config

    def test_get_ibkr_config_with_config(self):
        """Test getting IBKR configuration from provided config"""
        test_config = {
            'ibkr': {
                'host': '127.0.0.1',
                'port': 7497,
                'client_id': 1,
                'timeout': 60
            },
            'other_section': {
                'key': 'value'
            }
        }

        result = get_ibkr_config(test_config)

        assert result == test_config['ibkr']
        assert result['host'] == '127.0.0.1'
        assert result['port'] == 7497

    def test_get_ibkr_config_missing_section(self):
        """Test getting IBKR configuration when section is missing"""
        test_config = {
            'other_section': {
                'key': 'value'
            }
        }

        result = get_ibkr_config(test_config)

        assert result == {}

    def test_get_ibkr_config_without_config(self):
        """Test getting IBKR configuration without providing config (loads default)"""
        mock_config = {
            'ibkr': {
                'host': '127.0.0.1',
                'port': 7497
            }
        }

        with patch('ibkr_data_toolkit.utils.config.load_config', return_value=mock_config):
            result = get_ibkr_config()

            assert result == mock_config['ibkr']

    def test_get_data_cleaning_config_with_config(self):
        """Test getting data cleaning configuration from provided config"""
        test_config = {
            'data_cleaning': {
                'handle_missing': 'interpolate',
                'handle_outliers': 'cap',
                'add_features': True,
                'normalize': 'robust'
            },
            'other_section': {
                'key': 'value'
            }
        }

        result = get_data_cleaning_config(test_config)

        assert result == test_config['data_cleaning']
        assert result['handle_missing'] == 'interpolate'
        assert result['add_features'] == True

    def test_get_data_cleaning_config_missing_section(self):
        """Test getting data cleaning configuration when section is missing"""
        test_config = {
            'ibkr': {
                'host': '127.0.0.1'
            }
        }

        result = get_data_cleaning_config(test_config)

        assert result == {}

    def test_get_data_cleaning_config_without_config(self):
        """Test getting data cleaning configuration without providing config"""
        mock_config = {
            'data_cleaning': {
                'handle_missing': 'interpolate',
                'add_features': True
            }
        }

        with patch('ibkr_data_toolkit.utils.config.load_config', return_value=mock_config):
            result = get_data_cleaning_config()

            assert result == mock_config['data_cleaning']

    def test_get_file_paths_with_config(self):
        """Test getting file paths from provided config"""
        test_config = {
            'files': {
                'raw_data_dir': 'data/raw',
                'cleaned_data_dir': 'data/cleaned',
                'processed_data_dir': 'data/processed',
                'reports_dir': 'reports'
            },
            'other_section': {
                'key': 'value'
            }
        }

        result = get_file_paths(test_config)

        assert result == test_config['files']
        assert result['raw_data_dir'] == 'data/raw'
        assert result['reports_dir'] == 'reports'

    def test_get_file_paths_missing_section(self):
        """Test getting file paths when section is missing"""
        test_config = {
            'ibkr': {
                'host': '127.0.0.1'
            }
        }

        result = get_file_paths(test_config)

        assert result == {}

    def test_get_file_paths_without_config(self):
        """Test getting file paths without providing config"""
        mock_config = {
            'files': {
                'raw_data_dir': 'data/raw',
                'logs_dir': 'logs'
            }
        }

        with patch('ibkr_data_toolkit.utils.config.load_config', return_value=mock_config):
            result = get_file_paths()

            assert result == mock_config['files']

    def test_load_config_with_complex_structure(self, temp_directory):
        """Test loading configuration with complex nested structure"""
        complex_config = {
            'ibkr': {
                'host': '127.0.0.1',
                'port': 7497,
                'client_id': 1,
                'timeout': 60
            },
            'data_fetching': {
                'default_symbols': ['AAPL', 'MSFT', 'GOOGL'],
                'default_duration': '3 M',
                'default_bar_size': '1 day',
                'request_delay': 0.5
            },
            'data_cleaning': {
                'handle_missing': 'interpolate',
                'handle_outliers': 'cap',
                'add_features': True,
                'add_technical': True,
                'normalize': 'robust',
                'technical_indicators': {
                    'moving_averages': [10, 20, 50],
                    'rsi_period': 14
                }
            },
            'files': {
                'raw_data_dir': 'data/raw',
                'cleaned_data_dir': 'data/cleaned',
                'processed_data_dir': 'data/processed'
            }
        }

        config_file = os.path.join(temp_directory, 'complex_config.yaml')
        with open(config_file, 'w') as f:
            yaml.dump(complex_config, f)

        result = load_config(config_file)

        # Test nested access
        assert result['data_cleaning']['technical_indicators']['moving_averages'] == [10, 20, 50]
        assert result['data_fetching']['default_symbols'] == ['AAPL', 'MSFT', 'GOOGL']
        assert result['ibkr']['timeout'] == 60

    def test_config_functions_integration(self, temp_directory):
        """Test integration of all config functions together"""
        full_config = {
            'ibkr': {
                'host': '192.168.1.100',
                'port': 4001,
                'client_id': 10
            },
            'data_cleaning': {
                'handle_missing': 'drop',
                'normalize': 'standard'
            },
            'files': {
                'raw_data_dir': 'custom/raw',
                'logs_dir': 'custom/logs'
            }
        }

        config_file = os.path.join(temp_directory, 'integration_config.yaml')
        with open(config_file, 'w') as f:
            yaml.dump(full_config, f)

        # Load config
        loaded_config = load_config(config_file)

        # Test each getter function
        ibkr_config = get_ibkr_config(loaded_config)
        cleaning_config = get_data_cleaning_config(loaded_config)
        file_paths = get_file_paths(loaded_config)

        assert ibkr_config['host'] == '192.168.1.100'
        assert cleaning_config['handle_missing'] == 'drop'
        assert file_paths['raw_data_dir'] == 'custom/raw'

    def test_load_config_empty_file(self, temp_directory):
        """Test loading configuration from empty file"""
        empty_config_file = os.path.join(temp_directory, 'empty_config.yaml')
        with open(empty_config_file, 'w') as f:
            f.write('')

        result = load_config(empty_config_file)

        # Empty YAML file should return None
        assert result is None

    def test_load_config_with_environment_variables(self, temp_directory):
        """Test loading configuration that might reference environment variables"""
        # This test demonstrates how config could be extended to support env vars
        config_with_env = {
            'ibkr': {
                'host': '${IB_HOST:127.0.0.1}',  # Default syntax for env var with fallback
                'port': 7497
            }
        }

        config_file = os.path.join(temp_directory, 'env_config.yaml')
        with open(config_file, 'w') as f:
            yaml.dump(config_with_env, f)

        result = load_config(config_file)

        # Currently just loads as-is (env var expansion would be a future feature)
        assert result['ibkr']['host'] == '${IB_HOST:127.0.0.1}'

    def test_config_validation_types(self, temp_directory):
        """Test that configuration maintains correct data types"""
        typed_config = {
            'ibkr': {
                'host': '127.0.0.1',
                'port': 7497,  # int
                'client_id': 1,  # int
                'timeout': 60.5,  # float
                'enabled': True  # bool
            },
            'data_fetching': {
                'symbols': ['AAPL', 'MSFT'],  # list
                'request_delay': 0.5  # float
            }
        }

        config_file = os.path.join(temp_directory, 'typed_config.yaml')
        with open(config_file, 'w') as f:
            yaml.dump(typed_config, f)

        result = load_config(config_file)

        # Verify types are preserved
        assert isinstance(result['ibkr']['port'], int)
        assert isinstance(result['ibkr']['timeout'], float)
        assert isinstance(result['ibkr']['enabled'], bool)
        assert isinstance(result['data_fetching']['symbols'], list)
        assert isinstance(result['data_fetching']['request_delay'], float)