"""
Integration tests for the complete IBKR data pipeline
"""

import pytest
import pandas as pd
import numpy as np
import os
import sys
import tempfile
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(project_root, 'scripts'))

from main import IBKRPipeline


class TestPipelineIntegration:
    """Integration tests for the complete pipeline"""

    def test_pipeline_initialization(self, mock_config, temp_directory):
        """Test pipeline initialization"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(config_path='test_config.yaml', verbose=False)

            # Check that config was loaded (either mock or default structure)
            assert pipeline.config is not None
            assert 'ibkr' in pipeline.config
            assert 'data_fetching' in pipeline.config
            assert pipeline.pipeline_report is not None
            assert 'start_time' in pipeline.pipeline_report

    def test_setup_directories(self, mock_config, temp_directory):
        """Test directory setup"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)

            # Check that directories are created
            expected_dirs = ['data/raw', 'data/cleaned', 'data/processed', 'reports', 'visualizations', 'logs']
            for dir_name in expected_dirs:
                full_path = os.path.join(pipeline.project_root, dir_name)
                assert os.path.exists(full_path)

    @patch('main.IBKRDataFetcher')
    def test_step_1_fetch_data_success(self, mock_fetcher_class, mock_config, temp_directory):
        """Test successful data fetching step"""
        # Setup mock fetcher
        mock_fetcher = Mock()
        mock_fetcher.connect.return_value = True
        mock_fetcher.disconnect.return_value = None
        mock_fetcher.fetch_historical_data.return_value = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'open': np.random.uniform(90, 110, 10),
            'high': np.random.uniform(90, 110, 10),
            'low': np.random.uniform(90, 110, 10),
            'close': np.random.uniform(90, 110, 10),
            'volume': np.random.randint(1000000, 5000000, 10)
        })
        mock_fetcher.save_to_csv.return_value = None
        mock_fetcher_class.return_value = mock_fetcher

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            result = pipeline.step_1_fetch_data(['AAPL'])

            assert 'AAPL' in result
            assert isinstance(result['AAPL'], pd.DataFrame)
            assert len(result['AAPL']) == 10
            mock_fetcher.connect.assert_called_once()
            mock_fetcher.disconnect.assert_called_once()

    @patch('main.IBKRDataFetcher')
    def test_step_1_fetch_data_connection_failure(self, mock_fetcher_class, mock_config, temp_directory):
        """Test data fetching with connection failure"""
        # Setup mock fetcher with connection failure
        mock_fetcher = Mock()
        mock_fetcher.connect.return_value = False
        mock_fetcher_class.return_value = mock_fetcher

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)

            with pytest.raises(Exception, match="Failed to connect to IBKR"):
                pipeline.step_1_fetch_data(['AAPL'])

    @patch('main.DataCleaner')
    def test_step_2_clean_data_success(self, mock_cleaner_class, mock_config, temp_directory, sample_ohlcv_data):
        """Test successful data cleaning step"""
        # Create test raw data file
        raw_dir = os.path.join(temp_directory, 'data', 'raw')
        os.makedirs(raw_dir, exist_ok=True)
        raw_file = os.path.join(raw_dir, 'test_AAPL.csv')
        sample_ohlcv_data.to_csv(raw_file, index=False)

        # Setup mock cleaner
        mock_cleaner = Mock()
        mock_cleaner.clean_directory.return_value = {
            raw_file: {
                'success': True,
                'output_path': os.path.join(temp_directory, 'data', 'cleaned', 'cleaned_test_AAPL.csv')
            }
        }
        mock_cleaner.generate_cleaning_report.return_value = None
        mock_cleaner_class.return_value = mock_cleaner

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory
            result = pipeline.step_2_clean_data()

            assert len(result) == 1
            assert list(result.values())[0]['success'] == True
            mock_cleaner.clean_directory.assert_called_once()

    @patch('main.DataCleaner')
    def test_step_2_clean_data_no_raw_data(self, mock_cleaner_class, mock_config, temp_directory):
        """Test data cleaning with no raw data directory"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(config_path='test_config.yaml', verbose=False)
            pipeline.project_root = temp_directory

            # Remove the raw data directory to simulate missing directory
            raw_data_dir = os.path.join(temp_directory, "data", "raw")
            if os.path.exists(raw_data_dir):
                import shutil
                shutil.rmtree(raw_data_dir)

            with pytest.raises(Exception, match="No raw data directory found"):
                pipeline.step_2_clean_data()

    @patch('main.BatchProcessor')
    def test_step_3_calculate_indicators_success(self, mock_processor_class, mock_config, temp_directory, sample_cleaned_data):
        """Test successful indicator calculation step"""
        # Create test cleaned data file
        cleaned_dir = os.path.join(temp_directory, 'data', 'cleaned')
        os.makedirs(cleaned_dir, exist_ok=True)
        cleaned_file = os.path.join(cleaned_dir, 'cleaned_AAPL.csv')
        sample_cleaned_data.to_csv(cleaned_file, index=False)

        # Setup mock processor
        mock_processor = Mock()
        mock_processor.process_directory.return_value = {
            cleaned_file: {
                'success': True,
                'indicators_added': 50,
                'output_file': os.path.join(temp_directory, 'data', 'processed', 'indicators_AAPL.csv')
            }
        }
        mock_processor_class.return_value = mock_processor

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory
            result = pipeline.step_3_calculate_indicators(create_visualizations=False)

            assert len(result) == 1
            assert list(result.values())[0]['success'] == True
            assert list(result.values())[0]['indicators_added'] == 50

    @patch('main.BatchProcessor')
    def test_step_4_create_visualizations_success(self, mock_processor_class, mock_config, temp_directory, sample_indicators_data):
        """Test successful visualization creation step"""
        # Create test processed data file
        processed_dir = os.path.join(temp_directory, 'data', 'processed')
        os.makedirs(processed_dir, exist_ok=True)
        processed_file = os.path.join(processed_dir, 'indicators_AAPL.csv')
        sample_indicators_data.to_csv(processed_file, index=False)

        # Setup mock processor
        mock_processor = Mock()
        mock_processor.create_visualizations.return_value = {
            'AAPL': {
                'success': True,
                'comprehensive_chart': 'path/to/chart.png'
            }
        }
        mock_processor.create_comparison_analysis.return_value = {'success': True}
        mock_processor_class.return_value = mock_processor

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory
            pipeline.batch_processor = mock_processor

            # Should not raise exception
            pipeline.step_4_create_visualizations()

            mock_processor.create_visualizations.assert_called_once()
            mock_processor.create_comparison_analysis.assert_called_once()

    @patch('main.IBKRDataFetcher')
    @patch('main.DataCleaner')
    @patch('main.BatchProcessor')
    def test_run_full_pipeline_success(self, mock_processor_class, mock_cleaner_class,
                                      mock_fetcher_class, mock_config, temp_directory,
                                      sample_ohlcv_data):
        """Test complete pipeline execution"""
        # Setup mock components
        # Fetcher
        mock_fetcher = Mock()
        mock_fetcher.connect.return_value = True
        mock_fetcher.disconnect.return_value = None
        mock_fetcher.fetch_historical_data.return_value = sample_ohlcv_data
        mock_fetcher.save_to_csv.return_value = None
        mock_fetcher_class.return_value = mock_fetcher

        # Cleaner
        mock_cleaner = Mock()
        mock_cleaner.clean_directory.return_value = {
            'file1.csv': {'success': True, 'output_path': 'cleaned_file1.csv'}
        }
        mock_cleaner.generate_cleaning_report.return_value = None
        mock_cleaner_class.return_value = mock_cleaner

        # Processor
        mock_processor = Mock()
        mock_processor.process_directory.return_value = {
            'file1.csv': {'success': True, 'indicators_added': 50, 'output_file': 'processed_file1.csv'}
        }
        mock_processor.create_visualizations.return_value = {'AAPL': {'success': True}}
        mock_processor.create_comparison_analysis.return_value = {'success': True}
        mock_processor_class.return_value = mock_processor

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            result = pipeline.run_full_pipeline(
                symbols=['AAPL'],
                duration='1 M',
                skip_fetch=False,
                create_visualizations=True
            )

            assert result == True
            assert len(pipeline.pipeline_report['steps_completed']) > 0

    @patch('main.IBKRDataFetcher')
    def test_run_full_pipeline_fetch_failure(self, mock_fetcher_class, mock_config, temp_directory):
        """Test pipeline with fetching failure"""
        # Setup mock fetcher with failure
        mock_fetcher = Mock()
        mock_fetcher.connect.return_value = False
        mock_fetcher_class.return_value = mock_fetcher

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            result = pipeline.run_full_pipeline(symbols=['AAPL'])

            assert result == False
            assert 'Data Fetching' in pipeline.pipeline_report['errors']

    def test_run_quick_demo(self, mock_config, temp_directory):
        """Test quick demo mode"""
        with patch('main.load_config', return_value=mock_config):
            with patch.object(IBKRPipeline, 'run_full_pipeline', return_value=True) as mock_run:
                pipeline = IBKRPipeline(verbose=False)
                pipeline.project_root = temp_directory

                result = pipeline.run_quick_demo()

                assert result == True
                mock_run.assert_called_once()
                # Check that demo parameters were used
                call_args = mock_run.call_args
                assert call_args[1]['symbols'] == ['AAPL']
                assert call_args[1]['duration'] == '5 D'

    def test_generate_pipeline_report(self, mock_config, temp_directory):
        """Test pipeline report generation"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            # Setup mock report data
            pipeline.pipeline_report = {
                'start_time': datetime.now(),
                'end_time': datetime.now(),
                'steps_completed': ['Data Fetching', 'Data Cleaning'],
                'errors': [],
                'symbols_processed': ['AAPL', 'MSFT'],
                'files_generated': ['file1.csv', 'file2.csv']
            }

            pipeline.generate_pipeline_report()

            # Check that report file was created
            reports_dir = os.path.join(temp_directory, 'reports')
            report_files = [f for f in os.listdir(reports_dir) if f.startswith('pipeline_report_')]
            assert len(report_files) == 1

            # Check report content
            with open(os.path.join(reports_dir, report_files[0]), 'r') as f:
                content = f.read()
                assert 'IBKR DATA TOOLKIT - PIPELINE REPORT' in content
                assert 'Data Fetching' in content
                assert 'AAPL' in content

    def test_pipeline_error_handling(self, mock_config, temp_directory):
        """Test pipeline error handling and recovery"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(config_path='test_config.yaml', verbose=False)
            pipeline.project_root = temp_directory

            # Mock an error in step 1
            with patch.object(pipeline, 'step_1_fetch_data', side_effect=Exception("Test error")):
                result = pipeline.run_full_pipeline(symbols=['AAPL'])

                assert result == False
                assert len(pipeline.pipeline_report['errors']) > 0

    def test_pipeline_logging_setup(self, mock_config, temp_directory):
        """Test pipeline logging configuration"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            # Check that log directory was created
            logs_dir = os.path.join(temp_directory, 'logs')
            assert os.path.exists(logs_dir)

            # Check that logger was configured
            assert pipeline.logger is not None

    def test_pipeline_step_tracking(self, mock_config, temp_directory):
        """Test pipeline step tracking functionality"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)

            # Test step logging
            pipeline.log_step("Test Step", "started")
            pipeline.log_step("Test Step", "completed")
            pipeline.log_step("Failed Step", "error")

            assert "Test Step" in pipeline.pipeline_report['steps_completed']
            assert "Failed Step" in pipeline.pipeline_report['errors']

    def test_pipeline_configuration_override(self, temp_directory):
        """Test pipeline with configuration override"""
        custom_config = {
            'ibkr': {
                'host': '192.168.1.1',
                'port': 4001
            },
            'data_fetching': {
                'default_symbols': ['CUSTOM'],
                'default_duration': '2 M'
            }
        }

        with patch('main.load_config', return_value=custom_config):
            pipeline = IBKRPipeline(config_path='custom_config.yaml', verbose=False)

            assert pipeline.config['ibkr']['host'] == '192.168.1.1'
            assert pipeline.config['data_fetching']['default_symbols'] == ['CUSTOM']

    @patch('main.IBKRDataFetcher')
    @patch('main.DataCleaner')
    def test_pipeline_skip_fetch_mode(self, mock_cleaner_class, mock_fetcher_class,
                                     mock_config, temp_directory, sample_ohlcv_data):
        """Test pipeline with skip_fetch=True"""
        # Create existing raw data
        raw_dir = os.path.join(temp_directory, 'data', 'raw')
        os.makedirs(raw_dir, exist_ok=True)
        raw_file = os.path.join(raw_dir, 'existing_data.csv')
        sample_ohlcv_data.to_csv(raw_file, index=False)

        # Setup mock cleaner
        mock_cleaner = Mock()
        mock_cleaner.clean_directory.return_value = {raw_file: {'success': True, 'output_path': 'cleaned.csv'}}
        mock_cleaner.generate_cleaning_report.return_value = None
        mock_cleaner_class.return_value = mock_cleaner

        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            # Run with skip_fetch=True
            with patch.object(pipeline, 'step_3_calculate_indicators', return_value={'file': {'success': True}}):
                result = pipeline.run_full_pipeline(skip_fetch=True)

                assert result == True
                # Fetcher should not be called
                mock_fetcher_class.assert_not_called()
                # Cleaner should be called
                mock_cleaner.clean_directory.assert_called_once()

    def test_end_to_end_data_flow(self, mock_config, temp_directory):
        """Test end-to-end data flow without external dependencies"""
        with patch('main.load_config', return_value=mock_config):
            pipeline = IBKRPipeline(verbose=False)
            pipeline.project_root = temp_directory

            # Simulate the data flow
            # 1. Create mock raw data
            raw_dir = os.path.join(temp_directory, 'data', 'raw')
            os.makedirs(raw_dir, exist_ok=True)

            sample_data = pd.DataFrame({
                'date': pd.date_range('2023-01-01', periods=50),
                'open': np.random.uniform(90, 110, 50),
                'high': np.random.uniform(90, 110, 50),
                'low': np.random.uniform(90, 110, 50),
                'close': np.random.uniform(90, 110, 50),
                'volume': np.random.randint(1000000, 5000000, 50)
            })

            raw_file = os.path.join(raw_dir, 'test_AAPL.csv')
            sample_data.to_csv(raw_file, index=False)

            # 2. Test data cleaning
            from ibkr_data_toolkit.data_cleaner.cleaner import DataCleaner
            cleaner = DataCleaner(verbose=False)
            cleaned_data = cleaner.clean_data(sample_data, symbol='AAPL')

            assert len(cleaned_data.columns) > len(sample_data.columns)

            # Core OHLCV data should have no missing values
            core_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
            assert cleaned_data[core_columns].isnull().sum().sum() == 0

            # Technical indicators may have NaN values due to lookback periods - this is expected

            # 3. Test indicator calculation
            from ibkr_data_toolkit.indicator_calculators.calculator import IndicatorCalculator
            calculator = IndicatorCalculator(use_talib=False, verbose=False)
            indicators_data = calculator.calculate_all_indicators(cleaned_data.copy())

            # Check that we have key technical indicators present (may already exist from cleaning)
            expected_indicators = ['sma_', 'ema_', 'rsi', 'macd', 'bb_']
            for indicator in expected_indicators:
                matching_cols = [col for col in indicators_data.columns if indicator in col]
                assert len(matching_cols) > 0, f"Missing indicator type: {indicator}"
            assert 'sma_20' in indicators_data.columns
            assert 'rsi' in indicators_data.columns

            # Data should flow correctly through the pipeline
            assert len(indicators_data) == len(sample_data)  # Same number of rows