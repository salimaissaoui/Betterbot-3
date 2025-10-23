"""
Unit tests for indicator_calculators.batch_processor module
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
import tempfile
import os
import glob

from ibkr_data_toolkit.indicator_calculators.batch_processor import BatchProcessor


class TestBatchProcessor:
    """Test suite for BatchProcessor class"""

    def test_init_default_parameters(self):
        """Test initialization with default parameters"""
        processor = BatchProcessor()

        assert processor.parallel == True
        assert processor.verbose == True
        assert processor.max_workers >= 1
        assert isinstance(processor.processing_report, dict)

    def test_init_custom_parameters(self):
        """Test initialization with custom parameters"""
        processor = BatchProcessor(
            use_talib=False,
            parallel=False,
            max_workers=2,
            verbose=False
        )

        assert processor.parallel == False
        assert processor.verbose == False
        assert processor.max_workers == 2

    def test_extract_symbol_from_filename(self):
        """Test extracting symbol from various filename patterns"""
        processor = BatchProcessor()

        # Test different filename patterns
        test_cases = [
            ('cleaned_AAPL_20231201.csv', 'AAPL'),
            ('stock_data_MSFT_timestamp.csv', 'MSFT'),
            ('GOOGL.csv', 'GOOGL'),
            ('TSLA_data.csv', 'TSLA'),
            ('raw_data_NVDA_123456.csv', 'NVDA'),
        ]

        for filename, expected_symbol in test_cases:
            result = processor.extract_symbol_from_filename(filename)
            assert result == expected_symbol

    def test_extract_symbol_from_filename_fallback(self):
        """Test symbol extraction fallback behavior"""
        processor = BatchProcessor()

        # Test fallback to first part if no clear symbol found
        result = processor.extract_symbol_from_filename('somedata_file.csv')
        assert result == 'somedata'

    def test_process_single_file_success(self, temp_directory, sample_ohlcv_data):
        """Test processing a single file successfully"""
        # Create test file
        input_file = os.path.join(temp_directory, 'test_AAPL.csv')
        sample_ohlcv_data.to_csv(input_file, index=False)

        processor = BatchProcessor(use_talib=False, verbose=False)
        result = processor.process_single_file(input_file, temp_directory)

        assert result['success'] == True
        assert result['symbol'] == 'AAPL'
        assert result['indicators_added'] > 0
        assert os.path.exists(result['output_file'])

    def test_process_single_file_failure(self, temp_directory):
        """Test processing a file that doesn't exist"""
        processor = BatchProcessor()

        non_existent_file = os.path.join(temp_directory, 'nonexistent.csv')
        result = processor.process_single_file(non_existent_file, temp_directory)

        assert result['success'] == False
        assert 'error' in result

    def test_process_directory_sequential(self, temp_directory, sample_ohlcv_data):
        """Test processing directory with sequential processing"""
        # Create multiple test files
        symbols = ['AAPL', 'MSFT', 'GOOGL']
        for symbol in symbols:
            file_path = os.path.join(temp_directory, f'test_{symbol}.csv')
            sample_ohlcv_data.to_csv(file_path, index=False)

        processor = BatchProcessor(parallel=False, use_talib=False, verbose=False)
        results = processor.process_directory(temp_directory)

        assert len(results) == 3
        successful_results = [r for r in results.values() if r['success']]
        assert len(successful_results) == 3

    def test_process_directory_parallel(self, temp_directory, sample_ohlcv_data):
        """Test processing directory with parallel processing"""
        # Create multiple test files
        symbols = ['AAPL', 'MSFT']
        for symbol in symbols:
            file_path = os.path.join(temp_directory, f'test_{symbol}.csv')
            sample_ohlcv_data.to_csv(file_path, index=False)

        processor = BatchProcessor(parallel=True, max_workers=2, use_talib=False, verbose=False)
        results = processor.process_directory(temp_directory)

        assert len(results) == 2
        successful_results = [r for r in results.values() if r['success']]
        assert len(successful_results) == 2

    def test_process_directory_no_files(self, temp_directory):
        """Test processing directory with no CSV files"""
        processor = BatchProcessor()
        results = processor.process_directory(temp_directory)

        assert len(results) == 0

    def test_create_visualizations_success(self, temp_directory, sample_indicators_data):
        """Test creating visualizations"""
        # Create processed data file
        processed_dir = os.path.join(temp_directory, 'processed')
        os.makedirs(processed_dir, exist_ok=True)

        file_path = os.path.join(processed_dir, 'indicators_AAPL_test.csv')
        sample_indicators_data.to_csv(file_path, index=False)

        processor = BatchProcessor(verbose=False)

        with patch.object(processor, 'visualizer') as mock_visualizer:
            # Mock visualization methods
            mock_fig = Mock()
            mock_visualizer.plot_comprehensive_chart.return_value = mock_fig
            mock_visualizer.plot_momentum_indicators.return_value = (mock_fig, None)
            mock_visualizer.plot_volatility_indicators.return_value = (mock_fig, None)
            mock_visualizer.plot_volume_analysis.return_value = (mock_fig, None)

            # Mock savefig
            mock_fig.savefig = Mock()

            viz_results = processor.create_visualizations(processed_dir, temp_directory)

            assert 'AAPL' in viz_results
            assert viz_results['AAPL']['success'] == True

    def test_create_visualizations_no_files(self, temp_directory):
        """Test creating visualizations with no processed files"""
        processor = BatchProcessor()
        viz_results = processor.create_visualizations(temp_directory)

        assert len(viz_results) == 0

    def test_create_comparison_analysis_success(self, temp_directory, sample_indicators_data):
        """Test creating comparison analysis"""
        # Create multiple processed data files
        processed_dir = os.path.join(temp_directory, 'processed')
        os.makedirs(processed_dir, exist_ok=True)

        symbols = ['AAPL', 'MSFT']
        for symbol in symbols:
            file_path = os.path.join(processed_dir, f'indicators_{symbol}_test.csv')
            df = sample_indicators_data.copy()
            df['returns'] = np.random.normal(0, 0.02, len(df))  # Add returns for correlation
            df.to_csv(file_path, index=False)

        processor = BatchProcessor(verbose=False)

        # Mock visualization methods that might be called
        with patch.object(processor, 'visualizer', create=True) as mock_visualizer:
            mock_visualizer.create_indicator_heatmap = Mock()

            # Mock plt.savefig
            with patch('matplotlib.pyplot.savefig'):
                comparison_results = processor.create_comparison_analysis(processed_dir, output_dir=temp_directory)

                assert comparison_results.get('success') == True

    def test_create_comparison_analysis_no_files(self, temp_directory):
        """Test creating comparison analysis with no files"""
        processor = BatchProcessor()
        comparison_results = processor.create_comparison_analysis(temp_directory)

        assert len(comparison_results) == 0

    def test_calculate_max_drawdown(self):
        """Test maximum drawdown calculation"""
        processor = BatchProcessor()

        # Create price series with known drawdown
        prices = pd.Series([100, 110, 120, 90, 95, 105])  # 25% drawdown from 120 to 90
        max_dd = processor._calculate_max_drawdown(prices)

        assert max_dd < 0  # Drawdown should be negative
        assert abs(max_dd - (-0.25)) < 0.01  # Should be approximately -25%

    def test_generate_processing_report(self, temp_directory):
        """Test generating processing report"""
        processor = BatchProcessor()

        # Mock processing results
        mock_results = {
            'file1.csv': {
                'success': True,
                'symbol': 'AAPL',
                'indicators_added': 50,
                'final_shape': (100, 70)
            },
            'file2.csv': {
                'success': False,
                'symbol': 'MSFT',
                'error': 'Test error'
            }
        }

        processor._generate_processing_report(mock_results, temp_directory, temp_directory)

        # Check that report was created
        report_files = glob.glob(os.path.join(temp_directory, 'processing_report_*.txt'))
        assert len(report_files) == 1

        # Check report content
        with open(report_files[0], 'r') as f:
            content = f.read()
            assert 'BATCH PROCESSING REPORT' in content
            assert 'AAPL' in content
            assert 'MSFT' in content

    def test_get_processing_report(self):
        """Test getting processing report"""
        processor = BatchProcessor()

        # Set up mock report
        mock_report = {'test_key': 'test_value'}
        processor.processing_report = mock_report

        result = processor.get_processing_report()
        assert result == mock_report

    def test_correlation_analysis_creation(self, temp_directory):
        """Test correlation analysis creation"""
        processor = BatchProcessor()

        # Create mock datasets
        datasets = {}
        for symbol in ['AAPL', 'MSFT']:
            df = pd.DataFrame({
                'returns': np.random.normal(0, 0.02, 100),
                'volume': np.random.randint(1000000, 5000000, 100)
            })
            datasets[symbol] = df

        # Mock matplotlib.pyplot
        with patch('matplotlib.pyplot.savefig'):
            processor._create_correlation_analysis(datasets, temp_directory)

            # Check that correlation matrix file was created
            corr_files = glob.glob(os.path.join(temp_directory, 'correlation_matrix.csv'))
            assert len(corr_files) == 1

    def test_performance_comparison_creation(self, temp_directory):
        """Test performance comparison creation"""
        processor = BatchProcessor()

        # Create mock datasets with returns and close prices
        datasets = {}
        for symbol in ['AAPL', 'MSFT']:
            np.random.seed(42 if symbol == 'AAPL' else 123)  # Different seeds for variety
            returns = np.random.normal(0, 0.02, 100)
            close_prices = [100]
            for ret in returns[1:]:
                close_prices.append(close_prices[-1] * (1 + ret))

            df = pd.DataFrame({
                'returns': returns,
                'close': close_prices
            })
            datasets[symbol] = df

        processor._create_performance_comparison(datasets, temp_directory)

        # Check that performance comparison file was created
        perf_files = glob.glob(os.path.join(temp_directory, 'performance_comparison.csv'))
        assert len(perf_files) == 1

        # Verify content
        perf_df = pd.read_csv(perf_files[0])
        assert len(perf_df) == 2  # Two symbols
        assert 'symbol' in perf_df.columns
        assert 'sharpe_ratio' in perf_df.columns

    def test_signal_analysis_creation(self, temp_directory):
        """Test signal analysis creation"""
        processor = BatchProcessor()

        # Create mock datasets with trading signals
        datasets = {}
        for symbol in ['AAPL', 'MSFT']:
            df = pd.DataFrame({
                'buy_signal': np.random.choice([0, 1], 100, p=[0.9, 0.1]),
                'sell_signal': np.random.choice([0, 1], 100, p=[0.9, 0.1])
            })
            datasets[symbol] = df

        processor._create_signal_analysis(datasets, temp_directory)

        # Check that signal analysis file was created
        signal_files = glob.glob(os.path.join(temp_directory, 'signal_analysis.csv'))
        assert len(signal_files) == 1

        # Verify content
        signal_df = pd.read_csv(signal_files[0])
        assert len(signal_df) == 2  # Two symbols
        assert 'symbol' in signal_df.columns
        assert 'buy_signals' in signal_df.columns
        assert 'sell_signals' in signal_df.columns

    def test_log_method_verbose_true(self, capsys):
        """Test log method when verbose is True"""
        processor = BatchProcessor(verbose=True)
        processor.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" in captured.out

    def test_log_method_verbose_false(self, capsys):
        """Test log method when verbose is False"""
        processor = BatchProcessor(verbose=False)
        processor.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" not in captured.out

    def test_custom_config_processing(self, temp_directory, sample_ohlcv_data):
        """Test processing with custom configuration"""
        # Create test file
        input_file = os.path.join(temp_directory, 'test_AAPL.csv')
        sample_ohlcv_data.to_csv(input_file, index=False)

        # Custom config that disables some features
        custom_config = {
            'moving_averages': True,
            'momentum_indicators': False,
            'volatility_indicators': False,
            'volume_indicators': True,
            'custom_indicators': False,
            'trading_signals': False
        }

        processor = BatchProcessor(use_talib=False, verbose=False)
        result = processor.process_single_file(input_file, temp_directory, config=custom_config)

        assert result['success'] == True
        # Should have fewer indicators due to disabled categories
        assert result['indicators_added'] < 50

    def test_error_handling_corrupted_file(self, temp_directory):
        """Test error handling with corrupted CSV file"""
        # Create corrupted CSV file
        corrupted_file = os.path.join(temp_directory, 'corrupted.csv')
        with open(corrupted_file, 'w') as f:
            f.write("invalid,csv,content\n1,2,3,4,5,6,7,8,9")  # Wrong number of columns

        processor = BatchProcessor()
        result = processor.process_single_file(corrupted_file, temp_directory)

        assert result['success'] == False
        assert 'error' in result