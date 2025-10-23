"""
Pytest configuration and fixtures for IBKR Data Toolkit tests
"""

import pytest
import pandas as pd
import numpy as np
import os
import sys
import tempfile
import shutil
from datetime import datetime, timedelta
from unittest.mock import Mock, MagicMock

# Add src to path for imports
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(project_root, 'src'))

from ibkr_data_toolkit import IBKRDataFetcher, DataCleaner, IndicatorCalculator


@pytest.fixture
def sample_ohlcv_data():
    """Generate sample OHLCV data for testing"""
    np.random.seed(42)

    # Generate 100 days of realistic price data
    dates = pd.date_range('2023-01-01', periods=100, freq='D')

    # Start with base price and create realistic price movements
    base_price = 100.0
    returns = np.random.normal(0, 0.02, 100)  # 2% daily volatility
    prices = [base_price]

    for ret in returns[1:]:
        prices.append(prices[-1] * (1 + ret))

    # Create OHLC from close prices
    data = []
    for i, (date, close) in enumerate(zip(dates, prices)):
        # Generate realistic OHLC
        volatility = abs(np.random.normal(0, 0.01))
        high = close * (1 + volatility)
        low = close * (1 - volatility)
        open_price = close * (1 + np.random.normal(0, 0.005))

        # Ensure OHLC consistency
        high = max(high, open_price, close)
        low = min(low, open_price, close)

        volume = np.random.randint(1000000, 5000000)

        data.append({
            'date': date,
            'open': open_price,
            'high': high,
            'low': low,
            'close': close,
            'volume': volume
        })

    return pd.DataFrame(data)


@pytest.fixture
def sample_ohlcv_data_with_issues(sample_ohlcv_data):
    """Generate sample data with common data quality issues"""
    df = sample_ohlcv_data.copy()

    # Introduce issues
    # Missing values
    df.loc[10:12, 'volume'] = np.nan
    df.loc[20, 'close'] = np.nan

    # Outliers
    df.loc[30, 'close'] = df.loc[30, 'close'] * 3  # 300% spike
    df.loc[40, 'close'] = df.loc[40, 'close'] * 0.3  # 70% drop

    # OHLC inconsistencies
    df.loc[50, 'high'] = df.loc[50, 'low'] - 1  # High < Low

    # Zero values
    df.loc[60, 'volume'] = 0

    return df


@pytest.fixture
def sample_cleaned_data(sample_ohlcv_data):
    """Generate sample cleaned data with basic features"""
    df = sample_ohlcv_data.copy()

    # Add basic features that cleaner would add
    df['returns'] = df['close'].pct_change() * 100
    df['volume_sma_20'] = df['volume'].rolling(window=20).mean()
    df['volatility_20d'] = df['returns'].rolling(window=20).std()

    return df


@pytest.fixture
def sample_indicators_data(sample_cleaned_data):
    """Generate sample data with indicators"""
    df = sample_cleaned_data.copy()

    # Add common indicators
    df['sma_20'] = df['close'].rolling(window=20).mean()
    df['sma_50'] = df['close'].rolling(window=50).mean()
    df['rsi'] = 50 + np.random.normal(0, 15, len(df))  # Mock RSI
    df['rsi'] = df['rsi'].clip(0, 100)

    # Mock MACD
    df['macd'] = np.random.normal(0, 2, len(df))
    df['macd_signal'] = df['macd'].rolling(window=9).mean()
    df['macd_histogram'] = df['macd'] - df['macd_signal']

    return df


@pytest.fixture
def mock_ib_connection():
    """Mock IB connection for testing"""
    mock_ib = Mock()
    mock_ib.connect.return_value = True
    mock_ib.disconnect.return_value = None
    mock_ib.isConnected.return_value = True
    mock_ib.sleep.return_value = None

    # Mock historical data response
    mock_bar = Mock()
    mock_bar.date = datetime.now()
    mock_bar.open = 100.0
    mock_bar.high = 102.0
    mock_bar.low = 98.0
    mock_bar.close = 101.0
    mock_bar.volume = 1000000

    mock_ib.reqHistoricalData.return_value = [mock_bar] * 100

    return mock_ib


@pytest.fixture
def temp_directory():
    """Create temporary directory for tests"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_csv_file(sample_ohlcv_data, temp_directory):
    """Create temporary CSV file with sample data"""
    file_path = os.path.join(temp_directory, 'test_data.csv')
    sample_ohlcv_data.to_csv(file_path, index=False)
    return file_path


@pytest.fixture
def mock_config():
    """Mock configuration for testing"""
    return {
        'ibkr': {
            'host': '127.0.0.1',
            'port': 7497,
            'client_id': 1,
            'timeout': 60
        },
        'data_fetching': {
            'default_symbols': ['AAPL', 'MSFT'],
            'default_duration': '1 M',
            'default_bar_size': '1 day',
            'request_delay': 0.1
        },
        'data_cleaning': {
            'handle_missing': 'interpolate',
            'handle_outliers': 'cap',
            'add_features': True,
            'add_technical': True,
            'normalize': 'robust'
        }
    }


@pytest.fixture(autouse=True)
def setup_test_environment(temp_directory, monkeypatch):
    """Setup test environment"""
    # Change to temp directory for tests
    monkeypatch.chdir(temp_directory)

    # Create test data directories
    os.makedirs('data/raw', exist_ok=True)
    os.makedirs('data/cleaned', exist_ok=True)
    os.makedirs('data/processed', exist_ok=True)
    os.makedirs('reports', exist_ok=True)
    os.makedirs('logs', exist_ok=True)


class MockTALib:
    """Mock TA-Lib functions for testing"""

    @staticmethod
    def SMA(data, timeperiod=20):
        return pd.Series(data).rolling(window=timeperiod).mean()

    @staticmethod
    def EMA(data, timeperiod=20):
        return pd.Series(data).ewm(span=timeperiod).mean()

    @staticmethod
    def RSI(data, timeperiod=14):
        # Simple mock RSI calculation
        delta = pd.Series(data).diff()
        gain = delta.where(delta > 0, 0).rolling(window=timeperiod).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=timeperiod).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))

    @staticmethod
    def MACD(data, fastperiod=12, slowperiod=26, signalperiod=9):
        data_series = pd.Series(data)
        ema_fast = data_series.ewm(span=fastperiod).mean()
        ema_slow = data_series.ewm(span=slowperiod).mean()
        macd = ema_fast - ema_slow
        signal = macd.ewm(span=signalperiod).mean()
        histogram = macd - signal
        return macd, signal, histogram

    @staticmethod
    def BBANDS(data, timeperiod=20, nbdevup=2, nbdevdn=2):
        data_series = pd.Series(data)
        sma = data_series.rolling(window=timeperiod).mean()
        std = data_series.rolling(window=timeperiod).std()
        upper = sma + (std * nbdevup)
        lower = sma - (std * nbdevdn)
        return upper, sma, lower

    @staticmethod
    def ATR(high, low, close, timeperiod=14):
        high_series = pd.Series(high)
        low_series = pd.Series(low)
        close_series = pd.Series(close)

        tr1 = high_series - low_series
        tr2 = abs(high_series - close_series.shift(1))
        tr3 = abs(low_series - close_series.shift(1))

        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        return tr.rolling(window=timeperiod).mean()

    @staticmethod
    def STOCH(high, low, close, fastk_period=5, slowk_period=3, slowk_matype=0, slowd_period=3, slowd_matype=0):
        # Mock stochastic oscillator
        close_series = pd.Series(close)
        slowk = pd.Series([50.0] * len(close_series), index=close_series.index)
        slowd = pd.Series([50.0] * len(close_series), index=close_series.index)
        return slowk, slowd

    @staticmethod
    def STOCHF(high, low, close, fastk_period=5, fastd_period=3, fastd_matype=0):
        # Mock fast stochastic oscillator
        close_series = pd.Series(close)
        fastk = pd.Series([50.0] * len(close_series), index=close_series.index)
        fastd = pd.Series([50.0] * len(close_series), index=close_series.index)
        return fastk, fastd

    @staticmethod
    def WILLR(high, low, close, timeperiod=14):
        # Mock Williams %R
        close_series = pd.Series(close)
        return pd.Series([-50.0] * len(close_series), index=close_series.index)

    @staticmethod
    def ROC(data, timeperiod=10):
        # Mock Rate of Change
        data_series = pd.Series(data)
        return data_series.pct_change(periods=timeperiod) * 100

    @staticmethod
    def ADX(high, low, close, timeperiod=14):
        # Mock Average Directional Index
        close_series = pd.Series(close)
        return pd.Series([25.0] * len(close_series), index=close_series.index)

    @staticmethod
    def OBV(close, volume):
        # Mock On Balance Volume
        close_series = pd.Series(close)
        return pd.Series(volume).cumsum()

    @staticmethod
    def NATR(high, low, close, timeperiod=14):
        # Mock Normalized Average True Range
        close_series = pd.Series(close)
        return pd.Series([2.0] * len(close_series), index=close_series.index)

    @staticmethod
    def AD(high, low, close, volume):
        # Mock Accumulation/Distribution Line
        close_series = pd.Series(close)
        return pd.Series(volume).cumsum()

    @staticmethod
    def ADOSC(high, low, close, volume, fastperiod=3, slowperiod=10):
        # Mock A/D Oscillator
        close_series = pd.Series(close)
        return pd.Series([100.0] * len(close_series), index=close_series.index)

    @staticmethod
    def MFI(high, low, close, volume, timeperiod=14):
        # Mock Money Flow Index
        close_series = pd.Series(close)
        return pd.Series([50.0] * len(close_series), index=close_series.index)

    @staticmethod
    def CCI(high, low, close, timeperiod=14):
        # Mock Commodity Channel Index
        close_series = pd.Series(close)
        return pd.Series([0.0] * len(close_series), index=close_series.index)

    @staticmethod
    def TRIX(data, timeperiod=30):
        # Mock TRIX
        data_series = pd.Series(data)
        return pd.Series([0.1] * len(data_series), index=data_series.index)

    @staticmethod
    def ULTOSC(high, low, close, timeperiod1=7, timeperiod2=14, timeperiod3=28):
        # Mock Ultimate Oscillator
        close_series = pd.Series(close)
        return pd.Series([50.0] * len(close_series), index=close_series.index)

    @staticmethod
    def CMO(data, timeperiod=14):
        # Mock Chande Momentum Oscillator
        data_series = pd.Series(data)
        return pd.Series([10.0] * len(data_series), index=data_series.index)

    @staticmethod
    def AROON(high, low, timeperiod=14):
        # Mock Aroon indicator
        high_series = pd.Series(high)
        aroondown = pd.Series([50.0] * len(high_series), index=high_series.index)
        aroonup = pd.Series([50.0] * len(high_series), index=high_series.index)
        return aroondown, aroonup

    @staticmethod
    def AROONOSC(high, low, timeperiod=14):
        # Mock Aroon Oscillator
        high_series = pd.Series(high)
        return pd.Series([0.0] * len(high_series), index=high_series.index)

    @staticmethod
    def PLUS_DI(high, low, close, timeperiod=14):
        # Mock Plus Directional Indicator
        close_series = pd.Series(close)
        return pd.Series([25.0] * len(close_series), index=close_series.index)

    @staticmethod
    def MINUS_DI(high, low, close, timeperiod=14):
        # Mock Minus Directional Indicator
        close_series = pd.Series(close)
        return pd.Series([25.0] * len(close_series), index=close_series.index)

    @staticmethod
    def DX(high, low, close, timeperiod=14):
        # Mock Directional Movement Index
        close_series = pd.Series(close)
        return pd.Series([25.0] * len(close_series), index=close_series.index)


@pytest.fixture
def mock_talib(monkeypatch):
    """Mock TA-Lib for testing when not available"""
    mock_talib_obj = MockTALib()

    # Mock the module import
    import sys
    if 'talib' not in sys.modules:
        sys.modules['talib'] = mock_talib_obj

    return mock_talib_obj