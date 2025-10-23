"""
Unit tests for data_cleaner module
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch
import tempfile
import os

from ibkr_data_toolkit.data_cleaner.cleaner import DataCleaner


class TestDataCleaner:
    """Test suite for DataCleaner class"""

    def test_init_default_parameters(self):
        """Test initialization with default parameters"""
        cleaner = DataCleaner()

        assert cleaner.verbose == True
        assert isinstance(cleaner.cleaning_report, dict)

    def test_init_custom_parameters(self):
        """Test initialization with custom parameters"""
        cleaner = DataCleaner(verbose=False)

        assert cleaner.verbose == False

    def test_validate_data_structure_valid(self, sample_ohlcv_data):
        """Test validating data structure with valid data"""
        cleaner = DataCleaner()
        result = cleaner.validate_data_structure(sample_ohlcv_data)

        assert isinstance(result, pd.DataFrame)
        assert 'date' in result.columns
        assert pd.api.types.is_datetime64_any_dtype(result['date'])
        assert len(result) == len(sample_ohlcv_data)

    def test_validate_data_structure_missing_columns(self):
        """Test validating data structure with missing required columns"""
        cleaner = DataCleaner()
        invalid_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'open': [100] * 10,
            # Missing 'high', 'low', 'close', 'volume'
        })

        with pytest.raises(ValueError, match="Missing required columns"):
            cleaner.validate_data_structure(invalid_data)

    def test_validate_data_structure_type_conversion(self):
        """Test data type conversion during validation"""
        cleaner = DataCleaner()
        data_with_strings = pd.DataFrame({
            'date': ['2023-01-01', '2023-01-02', '2023-01-03'],
            'open': ['100.0', '101.0', '102.0'],
            'high': ['102.0', '103.0', '104.0'],
            'low': ['98.0', '99.0', '100.0'],
            'close': ['101.0', '102.0', '101.0'],
            'volume': ['1000000', '1100000', '1200000']
        })

        result = cleaner.validate_data_structure(data_with_strings)

        assert pd.api.types.is_numeric_dtype(result['open'])
        assert pd.api.types.is_numeric_dtype(result['high'])
        assert pd.api.types.is_numeric_dtype(result['low'])
        assert pd.api.types.is_numeric_dtype(result['close'])
        assert pd.api.types.is_numeric_dtype(result['volume'])

    def test_check_data_quality(self, sample_ohlcv_data_with_issues):
        """Test data quality checking"""
        cleaner = DataCleaner()
        report = cleaner.check_data_quality(sample_ohlcv_data_with_issues, 'TEST')

        assert 'symbol' in report
        assert report['symbol'] == 'TEST'
        assert 'total_rows' in report
        assert 'missing_values' in report
        assert 'zero_values' in report
        assert 'negative_values' in report
        assert 'ohlc_inconsistencies' in report

        # Should detect missing values
        assert report['missing_values']['volume'] > 0
        assert report['missing_values']['close'] > 0

    def test_handle_missing_data_interpolate(self, sample_ohlcv_data_with_issues):
        """Test handling missing data with interpolation"""
        cleaner = DataCleaner()
        result = cleaner.handle_missing_data(sample_ohlcv_data_with_issues, method='interpolate')

        # Should have no missing values after interpolation
        assert result.isnull().sum().sum() == 0

    def test_handle_missing_data_drop(self, sample_ohlcv_data_with_issues):
        """Test handling missing data by dropping rows"""
        cleaner = DataCleaner()
        original_length = len(sample_ohlcv_data_with_issues)
        result = cleaner.handle_missing_data(sample_ohlcv_data_with_issues, method='drop')

        # Should have fewer rows after dropping
        assert len(result) < original_length
        assert result.isnull().sum().sum() == 0

    def test_handle_missing_data_ffill(self, sample_ohlcv_data_with_issues):
        """Test handling missing data with forward fill"""
        cleaner = DataCleaner()
        result = cleaner.handle_missing_data(sample_ohlcv_data_with_issues, method='ffill')

        # Should have no missing values after forward fill
        assert result.isnull().sum().sum() == 0

    def test_fix_ohlc_inconsistencies(self, sample_ohlcv_data_with_issues):
        """Test fixing OHLC inconsistencies"""
        cleaner = DataCleaner()
        result = cleaner.fix_ohlc_inconsistencies(sample_ohlcv_data_with_issues)

        # Check OHLC consistency (excluding NaN values)
        # Use & instead of and, and handle NaN properly
        valid_rows = result[['open', 'high', 'low', 'close']].notna().all(axis=1)
        valid_data = result[valid_rows]

        if len(valid_data) > 0:
            assert (valid_data['high'] >= valid_data['open']).all()
            assert (valid_data['high'] >= valid_data['close']).all()
            assert (valid_data['low'] <= valid_data['open']).all()
            assert (valid_data['low'] <= valid_data['close']).all()
            assert (valid_data['high'] >= valid_data['low']).all()

    def test_detect_outliers_iqr(self, sample_ohlcv_data_with_issues):
        """Test outlier detection using IQR method"""
        cleaner = DataCleaner()
        outliers = cleaner.detect_outliers(sample_ohlcv_data_with_issues, method='iqr')

        assert isinstance(outliers, pd.Series)
        assert len(outliers) == len(sample_ohlcv_data_with_issues)
        assert outliers.dtype == bool
        assert outliers.sum() > 0  # Should detect some outliers

    def test_detect_outliers_zscore(self, sample_ohlcv_data_with_issues):
        """Test outlier detection using Z-score method"""
        cleaner = DataCleaner()
        outliers = cleaner.detect_outliers(sample_ohlcv_data_with_issues, method='zscore', threshold=2)

        assert isinstance(outliers, pd.Series)
        assert len(outliers) == len(sample_ohlcv_data_with_issues)
        assert outliers.dtype == bool

    def test_handle_outliers_cap(self, sample_ohlcv_data_with_issues):
        """Test handling outliers by capping"""
        cleaner = DataCleaner()
        outliers = cleaner.detect_outliers(sample_ohlcv_data_with_issues)
        result = cleaner.handle_outliers(sample_ohlcv_data_with_issues, method='cap', outlier_mask=outliers)

        assert len(result) == len(sample_ohlcv_data_with_issues)
        # Outliers should be capped at reasonable values
        assert result['close'].max() <= sample_ohlcv_data_with_issues['close'].quantile(0.95) * 1.1

    def test_handle_outliers_remove(self, sample_ohlcv_data_with_issues):
        """Test handling outliers by removal"""
        cleaner = DataCleaner()
        outliers = cleaner.detect_outliers(sample_ohlcv_data_with_issues)
        original_length = len(sample_ohlcv_data_with_issues)
        result = cleaner.handle_outliers(sample_ohlcv_data_with_issues, method='remove', outlier_mask=outliers)

        # Should have fewer rows after removing outliers
        assert len(result) < original_length

    def test_handle_outliers_interpolate(self, sample_ohlcv_data_with_issues):
        """Test handling outliers by interpolation"""
        cleaner = DataCleaner()
        outliers = cleaner.detect_outliers(sample_ohlcv_data_with_issues)
        result = cleaner.handle_outliers(sample_ohlcv_data_with_issues, method='interpolate', outlier_mask=outliers)

        assert len(result) == len(sample_ohlcv_data_with_issues)
        # Should have no missing values after interpolation
        assert result.isnull().sum().sum() == 0

    def test_add_basic_features(self, sample_ohlcv_data):
        """Test adding basic derived features"""
        cleaner = DataCleaner()
        result = cleaner.add_basic_features(sample_ohlcv_data)

        expected_features = [
            'price_range', 'price_change', 'price_change_pct',
            'returns', 'log_returns', 'volume_change',
            'volume_ma_20', 'volume_ratio', 'volatility_5d', 'volatility_20d'
        ]

        for feature in expected_features:
            assert feature in result.columns

        # Test feature calculations
        assert (result['price_range'] == result['high'] - result['low']).all()
        assert (result['price_change'] == result['close'] - result['open']).all()

    @patch('ibkr_data_toolkit.data_cleaner.cleaner.TALIB_AVAILABLE', True)
    def test_add_technical_indicators_with_talib(self, sample_ohlcv_data, mock_talib):
        """Test adding technical indicators with TA-Lib available"""
        cleaner = DataCleaner()

        with patch('ibkr_data_toolkit.data_cleaner.cleaner.talib', mock_talib):
            result = cleaner.add_technical_indicators(sample_ohlcv_data)

            expected_indicators = [
                'sma_10', 'sma_20', 'sma_50', 'ema_12', 'ema_26',
                'bb_upper', 'bb_middle', 'bb_lower', 'rsi',
                'macd', 'macd_signal', 'macd_histogram'
            ]

            for indicator in expected_indicators:
                assert indicator in result.columns

    def test_add_technical_indicators_without_talib(self, sample_ohlcv_data):
        """Test adding technical indicators without TA-Lib"""
        cleaner = DataCleaner()

        with patch('ibkr_data_toolkit.data_cleaner.cleaner.TALIB_AVAILABLE', False):
            # Should not raise an error
            result = cleaner.add_technical_indicators(sample_ohlcv_data)
            assert len(result) == len(sample_ohlcv_data)

    def test_add_time_features(self, sample_ohlcv_data):
        """Test adding time-based features"""
        cleaner = DataCleaner()
        result = cleaner.add_time_features(sample_ohlcv_data)

        expected_features = [
            'year', 'month', 'day_of_week', 'day_of_year', 'quarter',
            'is_monday', 'is_friday', 'is_month_end', 'is_quarter_end'
        ]

        for feature in expected_features:
            assert feature in result.columns

        # Test specific calculations
        assert result['is_monday'].dtype == int
        assert result['is_friday'].dtype == int

    def test_normalize_features(self, sample_cleaned_data):
        """Test feature normalization"""
        cleaner = DataCleaner()
        result = cleaner.normalize_features(sample_cleaned_data, method='robust')

        # Should have normalized versions of numeric columns
        normalized_columns = [col for col in result.columns if col.endswith('_normalized')]
        assert len(normalized_columns) > 0

        # Normalized features should have different distributions
        for col in ['close', 'volume']:
            if f'{col}_normalized' in result.columns:
                original_std = result[col].std()
                normalized_std = result[f'{col}_normalized'].std()
                assert abs(original_std - normalized_std) > 0.1

    def test_clean_data_default_config(self, sample_ohlcv_data_with_issues):
        """Test complete data cleaning with default configuration"""
        cleaner = DataCleaner()
        result = cleaner.clean_data(sample_ohlcv_data_with_issues, symbol='TEST')

        # Should have more columns after cleaning
        assert result.shape[1] > sample_ohlcv_data_with_issues.shape[1]

        # Core OHLCV data should have no missing values
        core_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        assert result[core_columns].isnull().sum().sum() == 0

        # Technical indicators may have NaN values due to lookback periods
        # This is expected behavior - ensure we have some valid data
        assert result.shape[0] > 0

        # Check that we have meaningful indicators
        indicator_columns = [col for col in result.columns if col not in core_columns]
        assert len(indicator_columns) > 10  # Should have added many indicators

        # Should have OHLC consistency
        assert (result['high'] >= result['low']).all()

    def test_clean_data_custom_config(self, sample_ohlcv_data_with_issues):
        """Test data cleaning with custom configuration"""
        cleaner = DataCleaner()
        custom_config = {
            'handle_missing': 'drop',
            'handle_outliers': 'remove',
            'add_features': False,
            'add_technical': False,
            'normalize': None,
            'add_time': False
        }

        original_length = len(sample_ohlcv_data_with_issues)
        result = cleaner.clean_data(sample_ohlcv_data_with_issues, symbol='TEST', config=custom_config)

        # Should have fewer rows due to dropping missing values and outliers
        assert len(result) < original_length

        # Should not have added many features
        basic_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        added_columns = [col for col in result.columns if col not in basic_columns]
        assert len(added_columns) < 10  # Minimal features added

    def test_clean_file(self, temp_csv_file, temp_directory):
        """Test cleaning a single CSV file"""
        cleaner = DataCleaner()
        result_df, output_path = cleaner.clean_file(temp_csv_file, temp_directory)

        assert isinstance(result_df, pd.DataFrame)
        assert os.path.exists(output_path)
        assert output_path.startswith(temp_directory)

        # Verify output file content
        saved_df = pd.read_csv(output_path)
        assert len(saved_df) == len(result_df)

    def test_clean_directory(self, temp_directory, sample_ohlcv_data):
        """Test cleaning all files in a directory"""
        # Create multiple test files
        symbols = ['AAPL', 'MSFT', 'GOOGL']
        for symbol in symbols:
            file_path = os.path.join(temp_directory, f'test_{symbol}.csv')
            sample_ohlcv_data.to_csv(file_path, index=False)

        cleaner = DataCleaner()
        results = cleaner.clean_directory(temp_directory)

        assert len(results) == 3
        assert all(result['success'] for result in results.values())

    def test_generate_cleaning_report(self, temp_directory):
        """Test generating cleaning report"""
        cleaner = DataCleaner()

        # Add some mock data to the cleaning report
        cleaner.cleaning_report = {
            'TEST': {
                'symbol': 'TEST',
                'total_rows': 100,
                'date_range': ('2023-01-01', '2023-12-31'),
                'missing_values': {'close': 5, 'volume': 3},
                'zero_values': {'volume': 1},
                'negative_values': {'close': 0},
                'ohlc_inconsistencies': 2
            }
        }

        report_path = os.path.join(temp_directory, 'test_report.txt')
        cleaner.generate_cleaning_report(report_path)

        assert os.path.exists(report_path)

        # Verify report content
        with open(report_path, 'r') as f:
            content = f.read()
            assert 'DATA CLEANING REPORT' in content
            assert 'TEST' in content
            assert 'Total rows: 100' in content

    def test_calculate_custom_indicators(self, sample_ohlcv_data):
        """Test calculating custom indicators"""
        cleaner = DataCleaner()

        custom_indicators = {
            'custom_ma': {'period': 30},
            'price_channels': {'period': 14},
            'volatility_ratio': {'short_period': 5, 'long_period': 15}
        }

        result = cleaner.calculate_custom_indicators(sample_ohlcv_data, custom_indicators)

        assert 'custom_ma_30' in result.columns
        assert 'price_channel_high' in result.columns
        assert 'price_channel_low' in result.columns
        assert 'price_channel_mid' in result.columns
        assert 'volatility_ratio' in result.columns

    def test_log_method_verbose_true(self, capsys):
        """Test log method when verbose is True"""
        cleaner = DataCleaner(verbose=True)
        cleaner.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" in captured.out

    def test_log_method_verbose_false(self, capsys):
        """Test log method when verbose is False"""
        cleaner = DataCleaner(verbose=False)
        cleaner.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" not in captured.out

    def test_error_handling_invalid_method(self, sample_ohlcv_data):
        """Test error handling with invalid methods"""
        cleaner = DataCleaner()

        # Should not raise error, but return original data or handle gracefully
        result = cleaner.handle_missing_data(sample_ohlcv_data, method='invalid_method')
        assert len(result) == len(sample_ohlcv_data)