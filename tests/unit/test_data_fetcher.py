"""
Unit tests for data_fetcher module
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
import tempfile
import os

from ibkr_data_toolkit.data_fetcher.fetcher import IBKRDataFetcher


class TestIBKRDataFetcher:
    """Test suite for IBKRDataFetcher class"""

    def test_init_default_parameters(self):
        """Test initialization with default parameters"""
        fetcher = IBKRDataFetcher()

        assert fetcher.host == '127.0.0.1'
        assert fetcher.port == 7497
        assert fetcher.client_id == 1
        assert fetcher.connected == False

    def test_init_custom_parameters(self):
        """Test initialization with custom parameters"""
        fetcher = IBKRDataFetcher(
            host='192.168.1.1',
            port=4001,
            client_id=5
        )

        assert fetcher.host == '192.168.1.1'
        assert fetcher.port == 4001
        assert fetcher.client_id == 5
        assert fetcher.connected == False

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_connect_success(self, mock_ib_class):
        """Test successful connection to IBKR"""
        # Setup mock
        mock_ib_instance = Mock()
        mock_ib_instance.connect.return_value = None
        mock_ib_class.return_value = mock_ib_instance

        fetcher = IBKRDataFetcher()
        result = fetcher.connect()

        assert result == True
        assert fetcher.connected == True
        mock_ib_instance.connect.assert_called_once_with('127.0.0.1', 7497, clientId=1)

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_connect_failure(self, mock_ib_class):
        """Test failed connection to IBKR"""
        # Setup mock to raise exception
        mock_ib_instance = Mock()
        mock_ib_instance.connect.side_effect = Exception("Connection failed")
        mock_ib_class.return_value = mock_ib_instance

        fetcher = IBKRDataFetcher()
        result = fetcher.connect()

        assert result == False
        assert fetcher.connected == False

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_disconnect(self, mock_ib_class):
        """Test disconnection from IBKR"""
        mock_ib_instance = Mock()
        mock_ib_class.return_value = mock_ib_instance

        fetcher = IBKRDataFetcher()
        fetcher.connected = True
        fetcher.disconnect()

        assert fetcher.connected == False
        mock_ib_instance.disconnect.assert_called_once()

    def test_create_stock_contract_default(self):
        """Test creating stock contract with default parameters"""
        fetcher = IBKRDataFetcher()
        contract = fetcher.create_stock_contract('AAPL')

        assert contract.symbol == 'AAPL'
        assert contract.exchange == 'SMART'
        assert contract.currency == 'USD'

    def test_create_stock_contract_custom(self):
        """Test creating stock contract with custom parameters"""
        fetcher = IBKRDataFetcher()
        contract = fetcher.create_stock_contract(
            'AAPL',
            exchange='NASDAQ',
            currency='EUR'
        )

        assert contract.symbol == 'AAPL'
        assert contract.exchange == 'NASDAQ'
        assert contract.currency == 'EUR'

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    @patch('ibkr_data_toolkit.data_fetcher.fetcher.util')
    def test_fetch_historical_data_success(self, mock_util, mock_ib_class):
        """Test successful historical data fetching"""
        # Setup mocks
        mock_ib_instance = Mock()
        mock_ib_class.return_value = mock_ib_instance

        # Mock historical data response
        mock_bars = [Mock() for _ in range(10)]
        mock_ib_instance.reqHistoricalData.return_value = mock_bars

        # Mock util.df conversion
        sample_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'open': np.random.uniform(90, 110, 10),
            'high': np.random.uniform(90, 110, 10),
            'low': np.random.uniform(90, 110, 10),
            'close': np.random.uniform(90, 110, 10),
            'volume': np.random.randint(1000000, 5000000, 10)
        })
        mock_util.df.return_value = sample_data

        fetcher = IBKRDataFetcher()
        fetcher.connected = True

        result = fetcher.fetch_historical_data('AAPL')

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 10
        assert 'symbol' in result.columns
        assert result['symbol'].iloc[0] == 'AAPL'
        mock_ib_instance.reqHistoricalData.assert_called_once()

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_fetch_historical_data_not_connected(self, mock_ib_class):
        """Test fetching data when not connected"""
        fetcher = IBKRDataFetcher()
        fetcher.connected = False

        result = fetcher.fetch_historical_data('AAPL')

        assert result is None

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_fetch_historical_data_no_data(self, mock_ib_class):
        """Test fetching data when no data is returned"""
        mock_ib_instance = Mock()
        mock_ib_instance.reqHistoricalData.return_value = []
        mock_ib_class.return_value = mock_ib_instance

        fetcher = IBKRDataFetcher()
        fetcher.connected = True

        result = fetcher.fetch_historical_data('INVALID')

        assert result is None

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    def test_fetch_historical_data_exception(self, mock_ib_class):
        """Test fetching data when exception occurs"""
        mock_ib_instance = Mock()
        mock_ib_instance.reqHistoricalData.side_effect = Exception("API Error")
        mock_ib_class.return_value = mock_ib_instance

        fetcher = IBKRDataFetcher()
        fetcher.connected = True

        result = fetcher.fetch_historical_data('AAPL')

        assert result is None

    @patch('ibkr_data_toolkit.data_fetcher.fetcher.IB')
    @patch('ibkr_data_toolkit.data_fetcher.fetcher.util')
    def test_fetch_multiple_symbols(self, mock_util, mock_ib_class):
        """Test fetching data for multiple symbols"""
        # Setup mocks
        mock_ib_instance = Mock()
        mock_ib_instance.reqHistoricalData.return_value = [Mock() for _ in range(10)]
        mock_ib_instance.sleep = Mock()
        mock_ib_class.return_value = mock_ib_instance

        # Mock util.df conversion
        sample_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'open': np.random.uniform(90, 110, 10),
            'high': np.random.uniform(90, 110, 10),
            'low': np.random.uniform(90, 110, 10),
            'close': np.random.uniform(90, 110, 10),
            'volume': np.random.randint(1000000, 5000000, 10)
        })
        mock_util.df.return_value = sample_data

        fetcher = IBKRDataFetcher()
        fetcher.connected = True

        symbols = ['AAPL', 'MSFT', 'GOOGL']
        result = fetcher.fetch_multiple_symbols(symbols)

        assert isinstance(result, dict)
        assert len(result) == 3
        assert 'AAPL' in result
        assert 'MSFT' in result
        assert 'GOOGL' in result

        # Verify sleep was called between requests
        assert mock_ib_instance.sleep.call_count == 3

    def test_save_to_csv_single_dataframe(self, temp_directory, sample_ohlcv_data):
        """Test saving single DataFrame to CSV"""
        fetcher = IBKRDataFetcher()

        # Add symbol column
        sample_ohlcv_data['symbol'] = 'AAPL'

        output_path = os.path.join(temp_directory, 'test_output')
        fetcher.save_to_csv(sample_ohlcv_data, output_path)

        # Check that file was created
        files = os.listdir(temp_directory)
        csv_files = [f for f in files if f.endswith('.csv')]
        assert len(csv_files) == 1

        # Verify content
        saved_data = pd.read_csv(os.path.join(temp_directory, csv_files[0]))
        assert len(saved_data) == len(sample_ohlcv_data)
        assert 'symbol' in saved_data.columns

    def test_save_to_csv_multiple_dataframes(self, temp_directory, sample_ohlcv_data):
        """Test saving multiple DataFrames to CSV"""
        fetcher = IBKRDataFetcher()

        # Create data for multiple symbols
        data_dict = {}
        for symbol in ['AAPL', 'MSFT', 'GOOGL']:
            df = sample_ohlcv_data.copy()
            df['symbol'] = symbol
            data_dict[symbol] = df

        output_path = os.path.join(temp_directory, 'test_output')
        fetcher.save_to_csv(data_dict, output_path)

        # Check that files were created
        files = os.listdir(temp_directory)
        csv_files = [f for f in files if f.endswith('.csv')]
        assert len(csv_files) == 3

        # Verify each file contains correct symbol data
        for symbol in ['AAPL', 'MSFT', 'GOOGL']:
            symbol_files = [f for f in csv_files if symbol in f]
            assert len(symbol_files) == 1

    def test_fetch_historical_data_custom_parameters(self, mock_ib_connection):
        """Test fetching data with custom parameters"""
        with patch('ibkr_data_toolkit.data_fetcher.fetcher.IB') as mock_ib_class:
            mock_ib_class.return_value = mock_ib_connection

            with patch('ibkr_data_toolkit.data_fetcher.fetcher.util') as mock_util:
                sample_data = pd.DataFrame({
                    'date': pd.date_range('2023-01-01', periods=5),
                    'open': [100, 101, 102, 101, 100],
                    'high': [102, 103, 104, 103, 102],
                    'low': [98, 99, 100, 99, 98],
                    'close': [101, 102, 101, 100, 101],
                    'volume': [1000000] * 5
                })
                mock_util.df.return_value = sample_data

                fetcher = IBKRDataFetcher()
                fetcher.connected = True

                result = fetcher.fetch_historical_data(
                    symbol='AAPL',
                    duration='5 D',
                    bar_size='1 hour',
                    what_to_show='MIDPOINT',
                    exchange='NASDAQ',
                    currency='EUR'
                )

                # Verify the reqHistoricalData was called with correct parameters
                mock_ib_connection.reqHistoricalData.assert_called_once()
                call_args = mock_ib_connection.reqHistoricalData.call_args

                # Check that custom parameters were used
                assert call_args[1]['durationStr'] == '5 D'
                assert call_args[1]['barSizeSetting'] == '1 hour'
                assert call_args[1]['whatToShow'] == 'MIDPOINT'

                assert result is not None
                assert len(result) == 5