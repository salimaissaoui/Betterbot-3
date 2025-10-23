"""
Unit tests for indicator_calculators.calculator module
"""

import pytest
import pandas as pd
import numpy as np
from unittest.mock import Mock, patch
import tempfile
import os

from ibkr_data_toolkit.indicator_calculators.calculator import IndicatorCalculator


class TestIndicatorCalculator:
    """Test suite for IndicatorCalculator class"""

    def test_init_default_parameters(self):
        """Test initialization with default parameters"""
        calculator = IndicatorCalculator()

        assert calculator.use_talib == True
        assert calculator.verbose == True
        assert isinstance(calculator.calculation_report, dict)

    def test_init_custom_parameters(self):
        """Test initialization with custom parameters"""
        calculator = IndicatorCalculator(use_talib=False, verbose=False)

        assert calculator.use_talib == False
        assert calculator.verbose == False

    def test_validate_data_valid(self, sample_ohlcv_data):
        """Test data validation with valid data"""
        calculator = IndicatorCalculator()
        result = calculator.validate_data(sample_ohlcv_data)

        assert isinstance(result, pd.DataFrame)
        assert all(col in result.columns for col in ['open', 'high', 'low', 'close', 'volume'])

    def test_validate_data_missing_columns(self):
        """Test data validation with missing columns"""
        calculator = IndicatorCalculator()
        invalid_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=10),
            'close': [100] * 10,
            # Missing other required columns
        })

        with pytest.raises(ValueError, match="Missing required columns"):
            calculator.validate_data(invalid_data)

    def test_calculate_moving_averages_with_talib(self, sample_ohlcv_data, mock_talib):
        """Test calculating moving averages with TA-Lib"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_moving_averages(sample_ohlcv_data)

            expected_columns = ['sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_100', 'sma_200']
            for col in expected_columns:
                assert col in result.columns

            # Test SMA calculation
            assert not result['sma_20'].isnull().all()

    def test_calculate_moving_averages_without_talib(self, sample_ohlcv_data):
        """Test calculating moving averages without TA-Lib"""
        calculator = IndicatorCalculator(use_talib=False)
        result = calculator.calculate_moving_averages(sample_ohlcv_data)

        expected_columns = ['sma_5', 'sma_10', 'sma_20', 'sma_50', 'sma_100', 'sma_200']
        for col in expected_columns:
            assert col in result.columns

        # Test manual SMA calculation
        expected_sma_20 = sample_ohlcv_data['close'].rolling(window=20).mean()
        pd.testing.assert_series_equal(result['sma_20'], expected_sma_20, check_names=False)

    def test_calculate_exponential_moving_averages(self, sample_ohlcv_data, mock_talib):
        """Test calculating exponential moving averages"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_exponential_moving_averages(sample_ohlcv_data)

            expected_columns = ['ema_12', 'ema_26', 'ema_50']
            for col in expected_columns:
                assert col in result.columns

    def test_calculate_macd(self, sample_ohlcv_data, mock_talib):
        """Test calculating MACD indicator"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_macd(sample_ohlcv_data)

            expected_columns = ['macd', 'macd_signal', 'macd_histogram', 'macd_bullish_crossover', 'macd_bearish_crossover']
            for col in expected_columns:
                assert col in result.columns

            # Test signal generation
            assert result['macd_bullish_crossover'].dtype == int
            assert result['macd_bearish_crossover'].dtype == int

    def test_calculate_macd_without_talib(self, sample_ohlcv_data):
        """Test calculating MACD without TA-Lib"""
        calculator = IndicatorCalculator(use_talib=False)
        result = calculator.calculate_macd(sample_ohlcv_data)

        expected_columns = ['macd', 'macd_signal', 'macd_histogram']
        for col in expected_columns:
            assert col in result.columns

    def test_calculate_rsi(self, sample_ohlcv_data, mock_talib):
        """Test calculating RSI indicator"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_rsi(sample_ohlcv_data)

            assert 'rsi' in result.columns
            assert 'rsi_overbought' in result.columns
            assert 'rsi_oversold' in result.columns

            # RSI should be between 0 and 100
            valid_rsi = result['rsi'].dropna()
            assert (valid_rsi >= 0).all()
            assert (valid_rsi <= 100).all()

    def test_calculate_rsi_without_talib(self, sample_ohlcv_data):
        """Test calculating RSI without TA-Lib"""
        calculator = IndicatorCalculator(use_talib=False)
        result = calculator.calculate_rsi(sample_ohlcv_data)

        assert 'rsi' in result.columns
        assert 'rsi_overbought' in result.columns
        assert 'rsi_oversold' in result.columns

    def test_calculate_stochastic(self, sample_ohlcv_data, mock_talib):
        """Test calculating Stochastic Oscillator"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_stochastic(sample_ohlcv_data)

            expected_columns = ['stoch_k', 'stoch_d', 'stoch_overbought', 'stoch_oversold']
            for col in expected_columns:
                assert col in result.columns

    def test_calculate_bollinger_bands(self, sample_ohlcv_data, mock_talib):
        """Test calculating Bollinger Bands"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_bollinger_bands(sample_ohlcv_data)

            expected_columns = ['bb_upper', 'bb_middle', 'bb_lower', 'bb_width', 'bb_position', 'bb_squeeze']
            for col in expected_columns:
                assert col in result.columns

            # Test BB relationships
            valid_rows = result[['bb_upper', 'bb_middle', 'bb_lower']].dropna()
            if not valid_rows.empty:
                assert (valid_rows['bb_upper'] >= valid_rows['bb_middle']).all()
                assert (valid_rows['bb_middle'] >= valid_rows['bb_lower']).all()

    def test_calculate_atr(self, sample_ohlcv_data, mock_talib):
        """Test calculating Average True Range"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_atr(sample_ohlcv_data)

            assert 'atr' in result.columns
            assert 'atr_percent' in result.columns

            # ATR should be positive
            valid_atr = result['atr'].dropna()
            if not valid_atr.empty:
                assert (valid_atr >= 0).all()

    def test_calculate_volume_indicators(self, sample_ohlcv_data, mock_talib):
        """Test calculating volume indicators"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_volume_indicators(sample_ohlcv_data)

            expected_columns = ['obv', 'ad_line', 'volume_sma_20', 'volume_ratio', 'vpt']
            for col in expected_columns:
                assert col in result.columns

    def test_calculate_ichimoku_cloud(self, sample_ohlcv_data):
        """Test calculating Ichimoku Cloud components"""
        calculator = IndicatorCalculator()
        result = calculator.calculate_ichimoku_cloud(sample_ohlcv_data)

        expected_columns = ['ichimoku_tenkan', 'ichimoku_kijun', 'ichimoku_senkou_a', 'ichimoku_senkou_b', 'ichimoku_chikou']
        for col in expected_columns:
            assert col in result.columns

    def test_calculate_fibonacci_retracements(self, sample_ohlcv_data):
        """Test calculating Fibonacci retracement levels"""
        calculator = IndicatorCalculator()
        result = calculator.calculate_fibonacci_retracements(sample_ohlcv_data)

        expected_columns = ['fib_23.6', 'fib_38.2', 'fib_50.0', 'fib_61.8']
        for col in expected_columns:
            assert col in result.columns

    def test_calculate_pivot_points(self, sample_ohlcv_data):
        """Test calculating pivot points"""
        calculator = IndicatorCalculator()
        result = calculator.calculate_pivot_points(sample_ohlcv_data)

        expected_columns = ['pivot_point', 'r1', 's1', 'r2', 's2', 'r3', 's3']
        for col in expected_columns:
            assert col in result.columns

    def test_calculate_market_profile_indicators(self, sample_ohlcv_data):
        """Test calculating market profile indicators"""
        calculator = IndicatorCalculator()
        result = calculator.calculate_market_profile_indicators(sample_ohlcv_data)

        expected_columns = ['typical_price', 'vwap', 'price_vs_vwap', 'volume_at_price', 'high_volume_node']
        for col in expected_columns:
            assert col in result.columns

    def test_generate_trading_signals(self, sample_indicators_data):
        """Test generating trading signals"""
        calculator = IndicatorCalculator()
        result = calculator.generate_trading_signals(sample_indicators_data)

        expected_columns = [
            'trend_bullish', 'trend_bearish', 'momentum_bullish', 'momentum_bearish',
            'volatility_breakout', 'buy_signal', 'sell_signal'
        ]
        for col in expected_columns:
            assert col in result.columns

        # Signals should be binary
        for col in expected_columns:
            assert result[col].dtype == int
            assert set(result[col].unique()).issubset({0, 1})

    def test_calculate_all_indicators_default_config(self, sample_ohlcv_data):
        """Test calculating all indicators with default configuration"""
        calculator = IndicatorCalculator(use_talib=False, verbose=False)

        # Record original column count before calculation
        original_columns = sample_ohlcv_data.shape[1]

        result = calculator.calculate_all_indicators(sample_ohlcv_data.copy())

        # Should have significantly more columns
        assert result.shape[1] > original_columns

        # Should contain key indicator categories
        indicator_prefixes = ['sma_', 'ema_', 'bb_', 'rsi', 'macd', 'stoch_', 'atr']
        for prefix in indicator_prefixes:
            matching_columns = [col for col in result.columns if col.startswith(prefix)]
            assert len(matching_columns) > 0

    def test_calculate_all_indicators_custom_config(self, sample_ohlcv_data):
        """Test calculating indicators with custom configuration"""
        calculator = IndicatorCalculator(use_talib=False, verbose=False)

        custom_config = {
            'moving_averages': True,
            'momentum_indicators': False,
            'volatility_indicators': True,
            'volume_indicators': False,
            'custom_indicators': False,
            'trading_signals': False
        }

        result = calculator.calculate_all_indicators(sample_ohlcv_data, custom_config)

        # Should have moving averages
        assert any(col.startswith('sma_') for col in result.columns)
        assert any(col.startswith('ema_') for col in result.columns)

        # Should have volatility indicators
        assert any(col.startswith('bb_') for col in result.columns)

        # Should not have momentum indicators
        assert 'rsi' not in result.columns

    def test_calculate_custom_indicators(self, sample_ohlcv_data):
        """Test calculating custom indicators"""
        calculator = IndicatorCalculator()

        custom_indicators = {
            'custom_ma': {'period': 30},
            'price_channels': {'period': 14},
            'volatility_ratio': {'short_period': 5, 'long_period': 15}
        }

        result = calculator.calculate_custom_indicators(sample_ohlcv_data, custom_indicators)

        expected_columns = ['custom_ma_30', 'price_channel_high', 'price_channel_low', 'price_channel_mid', 'volatility_ratio']
        for col in expected_columns:
            assert col in result.columns

    def test_get_calculation_summary(self, sample_ohlcv_data):
        """Test getting calculation summary"""
        calculator = IndicatorCalculator(use_talib=False, verbose=False)

        # Run calculation to populate report
        calculator.calculate_all_indicators(sample_ohlcv_data)

        summary = calculator.get_calculation_summary()

        assert isinstance(summary, dict)
        assert 'original_shape' in summary
        assert 'final_shape' in summary
        assert 'indicators_added' in summary
        assert 'columns_added' in summary

    def test_log_method_verbose_true(self, capsys):
        """Test log method when verbose is True"""
        calculator = IndicatorCalculator(verbose=True)
        calculator.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" in captured.out

    def test_log_method_verbose_false(self, capsys):
        """Test log method when verbose is False"""
        calculator = IndicatorCalculator(verbose=False)
        calculator.log("Test message")

        captured = capsys.readouterr()
        assert "Test message" not in captured.out

    def test_williams_r_calculation(self, sample_ohlcv_data, mock_talib):
        """Test Williams %R calculation"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_williams_r(sample_ohlcv_data)

            assert 'williams_r' in result.columns

            # Williams %R should be between -100 and 0
            valid_wr = result['williams_r'].dropna()
            if not valid_wr.empty:
                assert (valid_wr >= -100).all()
                assert (valid_wr <= 0).all()

    def test_roc_calculation(self, sample_ohlcv_data, mock_talib):
        """Test Rate of Change calculation"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_roc(sample_ohlcv_data)

            assert 'roc' in result.columns

    def test_adx_calculation(self, sample_ohlcv_data, mock_talib):
        """Test ADX calculation"""
        calculator = IndicatorCalculator(use_talib=True)

        with patch('ibkr_data_toolkit.indicator_calculators.calculator.talib', mock_talib):
            result = calculator.calculate_adx(sample_ohlcv_data)

            expected_columns = ['adx', 'plus_di', 'minus_di']
            for col in expected_columns:
                assert col in result.columns

    def test_keltner_channels_calculation(self, sample_ohlcv_data):
        """Test Keltner Channels calculation"""
        calculator = IndicatorCalculator()
        result = calculator.calculate_keltner_channels(sample_ohlcv_data)

        expected_columns = ['keltner_middle', 'keltner_upper', 'keltner_lower']
        for col in expected_columns:
            assert col in result.columns

    def test_error_handling_empty_dataframe(self):
        """Test error handling with empty DataFrame"""
        calculator = IndicatorCalculator()
        empty_df = pd.DataFrame()

        with pytest.raises(ValueError):
            calculator.validate_data(empty_df)

    def test_error_handling_insufficient_data(self):
        """Test error handling with insufficient data"""
        calculator = IndicatorCalculator()

        # Create minimal data
        minimal_data = pd.DataFrame({
            'date': pd.date_range('2023-01-01', periods=5),
            'open': [100] * 5,
            'high': [102] * 5,
            'low': [98] * 5,
            'close': [101] * 5,
            'volume': [1000000] * 5
        })

        # Should not raise error, but many indicators will be NaN
        result = calculator.calculate_all_indicators(minimal_data)
        assert len(result) == 5