#!/usr/bin/env python3
"""
Indicator Calculator for IBKR Data Toolkit

This module calculates various technical indicators using cleaned data from the data_cleaner.
Supports both TA-Lib and custom implementations for maximum flexibility.

Dependencies:
    pip install pandas numpy scipy TA-Lib matplotlib seaborn

Usage:
    from ibkr_data_toolkit.indicator_calculators import IndicatorCalculator

    calculator = IndicatorCalculator()
    df_with_indicators = calculator.calculate_all_indicators(df)
"""

import pandas as pd
import numpy as np
import warnings
from typing import Dict, List, Optional, Union
import logging

warnings.filterwarnings('ignore')

try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    print("Warning: TA-Lib not available. Using custom implementations.")

logging.basicConfig(level=logging.INFO)


class IndicatorCalculator:
    """
    Comprehensive technical indicator calculator

    Supports both TA-Lib and custom implementations for various technical indicators
    including trend, momentum, volatility, volume, and custom indicators.
    """

    def __init__(self, use_talib=True, verbose=True):
        """
        Initialize the indicator calculator

        Args:
            use_talib: Whether to use TA-Lib when available
            verbose: Enable verbose logging
        """
        self.use_talib = use_talib and TALIB_AVAILABLE
        self.verbose = verbose
        self.calculation_report = {}

        if self.verbose:
            if self.use_talib:
                logging.info("Using TA-Lib for technical indicators")
            else:
                logging.info("Using custom implementations for technical indicators")

    def log(self, message):
        """Log message if verbose mode is enabled"""
        if self.verbose:
            logging.info(message)
            print(message)  # Also print to stdout for test capture

    def validate_data(self, df):
        """Validate input data structure"""
        required_columns = ['open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")

        # Ensure numeric data
        for col in required_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        return df

    # ==================== TREND INDICATORS ====================

    def calculate_moving_averages(self, df, periods=[5, 10, 20, 50, 100, 200]):
        """Calculate Simple Moving Averages"""
        self.log("Calculating Moving Averages")

        for period in periods:
            if self.use_talib:
                df[f'sma_{period}'] = talib.SMA(df['close'], timeperiod=period)
            else:
                df[f'sma_{period}'] = df['close'].rolling(window=period).mean()

        return df

    def calculate_exponential_moving_averages(self, df, periods=[12, 26, 50]):
        """Calculate Exponential Moving Averages"""
        self.log("Calculating Exponential Moving Averages")

        for period in periods:
            if self.use_talib:
                df[f'ema_{period}'] = talib.EMA(df['close'], timeperiod=period)
            else:
                df[f'ema_{period}'] = df['close'].ewm(span=period).mean()

        return df

    def calculate_macd(self, df, fast=12, slow=26, signal=9):
        """Calculate MACD (Moving Average Convergence Divergence)"""
        self.log("Calculating MACD")

        if self.use_talib:
            macd, macdsignal, macdhist = talib.MACD(df['close'], fast, slow, signal)
            df['macd'] = macd
            df['macd_signal'] = macdsignal
            df['macd_histogram'] = macdhist
        else:
            # Custom MACD implementation
            ema_fast = df['close'].ewm(span=fast).mean()
            ema_slow = df['close'].ewm(span=slow).mean()
            df['macd'] = ema_fast - ema_slow
            df['macd_signal'] = df['macd'].ewm(span=signal).mean()
            df['macd_histogram'] = df['macd'] - df['macd_signal']

        # MACD signals
        df['macd_bullish_crossover'] = ((df['macd'] > df['macd_signal']) &
                                       (df['macd'].shift(1) <= df['macd_signal'].shift(1))).astype(int)
        df['macd_bearish_crossover'] = ((df['macd'] < df['macd_signal']) &
                                       (df['macd'].shift(1) >= df['macd_signal'].shift(1))).astype(int)

        return df

    def calculate_adx(self, df, period=14):
        """Calculate Average Directional Index (ADX)"""
        self.log("Calculating ADX")

        if self.use_talib:
            df['adx'] = talib.ADX(df['high'], df['low'], df['close'], timeperiod=period)
            df['plus_di'] = talib.PLUS_DI(df['high'], df['low'], df['close'], timeperiod=period)
            df['minus_di'] = talib.MINUS_DI(df['high'], df['low'], df['close'], timeperiod=period)
        else:
            # Custom ADX implementation
            high_diff = df['high'] - df['high'].shift(1)
            low_diff = df['low'].shift(1) - df['low']

            plus_dm = np.where((high_diff > low_diff) & (high_diff > 0), high_diff, 0)
            minus_dm = np.where((low_diff > high_diff) & (low_diff > 0), low_diff, 0)

            tr1 = df['high'] - df['low']
            tr2 = abs(df['high'] - df['close'].shift(1))
            tr3 = abs(df['low'] - df['close'].shift(1))
            true_range = np.maximum(tr1, np.maximum(tr2, tr3))

            # Smooth the values
            plus_dm_smooth = pd.Series(plus_dm).rolling(window=period).mean()
            minus_dm_smooth = pd.Series(minus_dm).rolling(window=period).mean()
            tr_smooth = pd.Series(true_range).rolling(window=period).mean()

            df['plus_di'] = 100 * (plus_dm_smooth / tr_smooth)
            df['minus_di'] = 100 * (minus_dm_smooth / tr_smooth)

            dx = 100 * abs(df['plus_di'] - df['minus_di']) / (df['plus_di'] + df['minus_di'])
            df['adx'] = dx.rolling(window=period).mean()

        return df

    # ==================== MOMENTUM INDICATORS ====================

    def calculate_rsi(self, df, period=14):
        """Calculate Relative Strength Index"""
        self.log("Calculating RSI")

        if self.use_talib:
            df['rsi'] = talib.RSI(df['close'], timeperiod=period)
        else:
            # Custom RSI implementation
            delta = df['close'].diff()
            gain = delta.where(delta > 0, 0)
            loss = -delta.where(delta < 0, 0)

            avg_gain = gain.rolling(window=period).mean()
            avg_loss = loss.rolling(window=period).mean()

            rs = avg_gain / avg_loss
            df['rsi'] = 100 - (100 / (1 + rs))

        # RSI signals
        df['rsi_overbought'] = (df['rsi'] > 70).astype(int)
        df['rsi_oversold'] = (df['rsi'] < 30).astype(int)

        return df

    def calculate_stochastic(self, df, k_period=14, d_period=3):
        """Calculate Stochastic Oscillator"""
        self.log("Calculating Stochastic Oscillator")

        if self.use_talib:
            slowk, slowd = talib.STOCH(df['high'], df['low'], df['close'],
                                      fastk_period=k_period, slowk_period=d_period,
                                      slowd_period=d_period)
            df['stoch_k'] = slowk
            df['stoch_d'] = slowd
        else:
            # Custom Stochastic implementation
            lowest_low = df['low'].rolling(window=k_period).min()
            highest_high = df['high'].rolling(window=k_period).max()

            df['stoch_k'] = 100 * ((df['close'] - lowest_low) / (highest_high - lowest_low))
            df['stoch_d'] = df['stoch_k'].rolling(window=d_period).mean()

        # Stochastic signals
        df['stoch_overbought'] = ((df['stoch_k'] > 80) & (df['stoch_d'] > 80)).astype(int)
        df['stoch_oversold'] = ((df['stoch_k'] < 20) & (df['stoch_d'] < 20)).astype(int)

        return df

    def calculate_williams_r(self, df, period=14):
        """Calculate Williams %R"""
        self.log("Calculating Williams %R")

        if self.use_talib:
            df['williams_r'] = talib.WILLR(df['high'], df['low'], df['close'], timeperiod=period)
        else:
            # Custom Williams %R implementation
            highest_high = df['high'].rolling(window=period).max()
            lowest_low = df['low'].rolling(window=period).min()
            df['williams_r'] = -100 * ((highest_high - df['close']) / (highest_high - lowest_low))

        return df

    def calculate_roc(self, df, period=10):
        """Calculate Rate of Change"""
        self.log("Calculating Rate of Change")

        if self.use_talib:
            df['roc'] = talib.ROC(df['close'], timeperiod=period)
        else:
            df['roc'] = ((df['close'] - df['close'].shift(period)) / df['close'].shift(period)) * 100

        return df

    # ==================== VOLATILITY INDICATORS ====================

    def calculate_bollinger_bands(self, df, period=20, std_dev=2):
        """Calculate Bollinger Bands"""
        self.log("Calculating Bollinger Bands")

        if self.use_talib:
            upper, middle, lower = talib.BBANDS(df['close'], timeperiod=period, nbdevup=std_dev, nbdevdn=std_dev)
            df['bb_upper'] = upper
            df['bb_middle'] = middle
            df['bb_lower'] = lower
        else:
            # Custom Bollinger Bands implementation
            df['bb_middle'] = df['close'].rolling(window=period).mean()
            bb_std = df['close'].rolling(window=period).std()
            df['bb_upper'] = df['bb_middle'] + (bb_std * std_dev)
            df['bb_lower'] = df['bb_middle'] - (bb_std * std_dev)

        # Bollinger Band indicators
        df['bb_width'] = df['bb_upper'] - df['bb_lower']
        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])
        df['bb_squeeze'] = (df['bb_width'] < df['bb_width'].rolling(window=20).mean() * 0.8).astype(int)

        return df

    def calculate_atr(self, df, period=14):
        """Calculate Average True Range"""
        self.log("Calculating Average True Range")

        if self.use_talib:
            df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=period)
        else:
            # Custom ATR implementation
            tr1 = df['high'] - df['low']
            tr2 = abs(df['high'] - df['close'].shift(1))
            tr3 = abs(df['low'] - df['close'].shift(1))
            true_range = np.maximum(tr1, np.maximum(tr2, tr3))
            df['atr'] = pd.Series(true_range).rolling(window=period).mean()

        # ATR-based indicators
        df['atr_percent'] = (df['atr'] / df['close']) * 100

        return df

    def calculate_keltner_channels(self, df, period=20, multiplier=2):
        """Calculate Keltner Channels"""
        self.log("Calculating Keltner Channels")

        # Ensure ATR is calculated
        if 'atr' not in df.columns:
            df = self.calculate_atr(df, period)

        df['keltner_middle'] = df['close'].ewm(span=period).mean()
        df['keltner_upper'] = df['keltner_middle'] + (multiplier * df['atr'])
        df['keltner_lower'] = df['keltner_middle'] - (multiplier * df['atr'])

        return df

    # ==================== VOLUME INDICATORS ====================

    def calculate_volume_indicators(self, df):
        """Calculate various volume-based indicators"""
        self.log("Calculating Volume Indicators")

        # On Balance Volume
        if self.use_talib:
            df['obv'] = talib.OBV(df['close'], df['volume'])
        else:
            # Custom OBV implementation
            df['price_change'] = df['close'].diff()
            df['volume_direction'] = np.where(df['price_change'] > 0, df['volume'],
                                            np.where(df['price_change'] < 0, -df['volume'], 0))
            df['obv'] = df['volume_direction'].cumsum()
            df.drop(['price_change', 'volume_direction'], axis=1, inplace=True)

        # Accumulation/Distribution Line
        if self.use_talib:
            df['ad_line'] = talib.AD(df['high'], df['low'], df['close'], df['volume'])
        else:
            # Custom A/D Line implementation
            clv = ((df['close'] - df['low']) - (df['high'] - df['close'])) / (df['high'] - df['low'])
            clv = clv.fillna(0)  # Handle division by zero
            df['ad_line'] = (clv * df['volume']).cumsum()

        # Volume Moving Averages
        df['volume_sma_20'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_sma_20']

        # Volume Price Trend
        df['vpt'] = ((df['close'].pct_change() * df['volume']).cumsum())

        return df

    # ==================== CUSTOM INDICATORS ====================

    def calculate_ichimoku_cloud(self, df):
        """Calculate Ichimoku Cloud components"""
        self.log("Calculating Ichimoku Cloud")

        # Tenkan-sen (Conversion Line): (9-period high + 9-period low)/2
        period9_high = df['high'].rolling(window=9).max()
        period9_low = df['low'].rolling(window=9).min()
        df['ichimoku_tenkan'] = (period9_high + period9_low) / 2

        # Kijun-sen (Base Line): (26-period high + 26-period low)/2
        period26_high = df['high'].rolling(window=26).max()
        period26_low = df['low'].rolling(window=26).min()
        df['ichimoku_kijun'] = (period26_high + period26_low) / 2

        # Senkou Span A (Leading Span A): (Conversion Line + Base Line)/2
        df['ichimoku_senkou_a'] = ((df['ichimoku_tenkan'] + df['ichimoku_kijun']) / 2).shift(26)

        # Senkou Span B (Leading Span B): (52-period high + 52-period low)/2
        period52_high = df['high'].rolling(window=52).max()
        period52_low = df['low'].rolling(window=52).min()
        df['ichimoku_senkou_b'] = ((period52_high + period52_low) / 2).shift(26)

        # Chikou Span (Lagging Span): Close shifted back 26 periods
        df['ichimoku_chikou'] = df['close'].shift(-26)

        return df

    def calculate_fibonacci_retracements(self, df, lookback=50):
        """Calculate dynamic Fibonacci retracement levels"""
        self.log("Calculating Fibonacci Retracements")

        # Calculate rolling high and low
        rolling_high = df['high'].rolling(window=lookback).max()
        rolling_low = df['low'].rolling(window=lookback).min()

        # Calculate Fibonacci levels
        diff = rolling_high - rolling_low
        df['fib_23.6'] = rolling_high - 0.236 * diff
        df['fib_38.2'] = rolling_high - 0.382 * diff
        df['fib_50.0'] = rolling_high - 0.500 * diff
        df['fib_61.8'] = rolling_high - 0.618 * diff

        return df

    def calculate_pivot_points(self, df):
        """Calculate Pivot Points"""
        self.log("Calculating Pivot Points")

        # Calculate pivot point (PP)
        df['pivot_point'] = (df['high'].shift(1) + df['low'].shift(1) + df['close'].shift(1)) / 3

        # Calculate support and resistance levels
        df['r1'] = 2 * df['pivot_point'] - df['low'].shift(1)
        df['s1'] = 2 * df['pivot_point'] - df['high'].shift(1)
        df['r2'] = df['pivot_point'] + (df['high'].shift(1) - df['low'].shift(1))
        df['s2'] = df['pivot_point'] - (df['high'].shift(1) - df['low'].shift(1))
        df['r3'] = df['high'].shift(1) + 2 * (df['pivot_point'] - df['low'].shift(1))
        df['s3'] = df['low'].shift(1) - 2 * (df['high'].shift(1) - df['pivot_point'])

        return df

    def calculate_market_profile_indicators(self, df):
        """Calculate market profile and price action indicators"""
        self.log("Calculating Market Profile Indicators")

        # VWAP (Volume Weighted Average Price)
        df['typical_price'] = (df['high'] + df['low'] + df['close']) / 3
        df['vwap'] = (df['typical_price'] * df['volume']).cumsum() / df['volume'].cumsum()

        # Price relative to VWAP
        df['price_vs_vwap'] = df['close'] / df['vwap'] - 1

        # Volume Profile approximation
        df['volume_at_price'] = df['volume'] / (df['high'] - df['low'] + 0.01)  # Volume per price unit

        # High Volume Nodes (simplified)
        volume_ma = df['volume'].rolling(window=20).mean()
        df['high_volume_node'] = (df['volume'] > volume_ma * 1.5).astype(int)

        return df

    # ==================== SIGNAL GENERATION ====================

    def generate_trading_signals(self, df):
        """Generate composite trading signals"""
        self.log("Generating Trading Signals")

        # Trend signals
        df['trend_bullish'] = (
            (df['close'] > df['sma_20']) &
            (df['sma_20'] > df['sma_50']) &
            (df['macd'] > df['macd_signal'])
        ).astype(int)

        df['trend_bearish'] = (
            (df['close'] < df['sma_20']) &
            (df['sma_20'] < df['sma_50']) &
            (df['macd'] < df['macd_signal'])
        ).astype(int)

        # Momentum signals (check if columns exist)
        momentum_bullish_conditions = [(df['rsi'] > 50), (df['rsi'] < 70)]
        momentum_bearish_conditions = [(df['rsi'] < 50), (df['rsi'] > 30)]

        if 'stoch_k' in df.columns and 'stoch_d' in df.columns:
            momentum_bullish_conditions.append(df['stoch_k'] > df['stoch_d'])
            momentum_bearish_conditions.append(df['stoch_k'] < df['stoch_d'])

        df['momentum_bullish'] = pd.Series(True, index=df.index)
        for condition in momentum_bullish_conditions:
            df['momentum_bullish'] &= condition
        df['momentum_bullish'] = df['momentum_bullish'].astype(int)

        df['momentum_bearish'] = pd.Series(True, index=df.index)
        for condition in momentum_bearish_conditions:
            df['momentum_bearish'] &= condition
        df['momentum_bearish'] = df['momentum_bearish'].astype(int)

        # Volatility signals (check if Bollinger Bands exist)
        if 'bb_upper' in df.columns and 'bb_lower' in df.columns:
            df['volatility_breakout'] = (
                (df['close'] > df['bb_upper']) |
                (df['close'] < df['bb_lower'])
            ).astype(int)
        else:
            df['volatility_breakout'] = 0

        # Composite signals
        df['buy_signal'] = (
            df['trend_bullish'] &
            df['momentum_bullish'] &
            (df['rsi'] < 70)
        ).astype(int)

        df['sell_signal'] = (
            df['trend_bearish'] &
            df['momentum_bearish'] &
            (df['rsi'] > 30)
        ).astype(int)

        return df

    # ==================== MAIN CALCULATION METHODS ====================

    def calculate_all_indicators(self, df, config=None):
        """Calculate all technical indicators"""
        if config is None:
            config = {
                'moving_averages': True,
                'momentum_indicators': True,
                'volatility_indicators': True,
                'volume_indicators': True,
                'custom_indicators': True,
                'trading_signals': True
            }

        self.log("Starting comprehensive indicator calculation")

        # Validate data
        df = self.validate_data(df)
        original_shape = df.shape

        # Calculate indicators by category
        if config.get('moving_averages', True):
            df = self.calculate_moving_averages(df)
            df = self.calculate_exponential_moving_averages(df)
            df = self.calculate_macd(df)
            df = self.calculate_adx(df)

        if config.get('momentum_indicators', True):
            df = self.calculate_rsi(df)
            df = self.calculate_stochastic(df)
            df = self.calculate_williams_r(df)
            df = self.calculate_roc(df)

        if config.get('volatility_indicators', True):
            df = self.calculate_bollinger_bands(df)
            df = self.calculate_atr(df)
            df = self.calculate_keltner_channels(df)

        if config.get('volume_indicators', True):
            df = self.calculate_volume_indicators(df)

        if config.get('custom_indicators', True):
            df = self.calculate_ichimoku_cloud(df)
            df = self.calculate_fibonacci_retracements(df)
            df = self.calculate_pivot_points(df)
            df = self.calculate_market_profile_indicators(df)

        if config.get('trading_signals', True):
            df = self.generate_trading_signals(df)

        final_shape = df.shape
        indicators_added = final_shape[1] - original_shape[1]

        self.log(f"Calculation completed: {indicators_added} indicators added")
        self.log(f"Final data shape: {final_shape}")

        # Store calculation report
        self.calculation_report = {
            'original_shape': original_shape,
            'final_shape': final_shape,
            'indicators_added': indicators_added,
            'columns_added': list(df.columns[original_shape[1]:])
        }

        return df

    def calculate_custom_indicators(self, df, indicators_config):
        """Calculate custom indicators based on configuration"""
        self.log("Calculating custom indicators")

        for indicator_name, indicator_config in indicators_config.items():
            if indicator_name == 'custom_ma':
                period = indicator_config.get('period', 20)
                df[f'custom_ma_{period}'] = df['close'].rolling(window=period).mean()

            elif indicator_name == 'price_channels':
                period = indicator_config.get('period', 20)
                df['price_channel_high'] = df['high'].rolling(window=period).max()
                df['price_channel_low'] = df['low'].rolling(window=period).min()
                df['price_channel_mid'] = (df['price_channel_high'] + df['price_channel_low']) / 2

            elif indicator_name == 'volatility_ratio':
                short_period = indicator_config.get('short_period', 10)
                long_period = indicator_config.get('long_period', 20)
                short_vol = df['close'].rolling(window=short_period).std()
                long_vol = df['close'].rolling(window=long_period).std()
                df['volatility_ratio'] = short_vol / long_vol

        return df

    def get_calculation_summary(self):
        """Get summary of calculation results"""
        return self.calculation_report


def main():
    """Example usage of the IndicatorCalculator"""
    import os
    import glob

    print("IBKR Indicator Calculator - Example Usage")
    print("=" * 50)

    # Initialize calculator
    calculator = IndicatorCalculator(use_talib=True, verbose=True)

    # Look for cleaned data files
    data_path = "../../../data/cleaned/"
    if not os.path.exists(data_path):
        data_path = "../data/cleaned/"

    if os.path.exists(data_path):
        csv_files = glob.glob(os.path.join(data_path, "*.csv"))

        if csv_files:
            # Process first available file
            file_path = csv_files[0]
            print(f"Processing: {file_path}")

            # Load data
            df = pd.read_csv(file_path)
            print(f"Loaded data shape: {df.shape}")

            # Calculate all indicators
            df_with_indicators = calculator.calculate_all_indicators(df)

            # Save results
            output_path = file_path.replace("cleaned_", "indicators_")
            df_with_indicators.to_csv(output_path, index=False)

            # Display summary
            summary = calculator.get_calculation_summary()
            print(f"\nCalculation Summary:")
            print(f"Original columns: {summary['original_shape'][1]}")
            print(f"Final columns: {summary['final_shape'][1]}")
            print(f"Indicators added: {summary['indicators_added']}")
            print(f"Output saved to: {output_path}")

        else:
            print(f"No CSV files found in {data_path}")
    else:
        print(f"Data directory not found: {data_path}")
        print("Please ensure you have cleaned data available")


if __name__ == "__main__":
    main()