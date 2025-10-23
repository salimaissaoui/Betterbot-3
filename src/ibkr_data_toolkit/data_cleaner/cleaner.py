#!/usr/bin/env python3
"""
IBKR Data Cleaner

This script cleans and prepares IBKR historical data for analysis and modeling.
Handles missing data, outliers, validation, and feature engineering.

Dependencies:
    pip install pandas numpy scipy scikit-learn ta-lib

Usage:
    python data_cleaner.py input_file.csv
    python data_cleaner.py --directory data_folder/
"""

import pandas as pd
import numpy as np
import argparse
import glob
import os
from datetime import datetime, timedelta
from scipy import stats
from sklearn.preprocessing import StandardScaler, RobustScaler
import warnings
warnings.filterwarnings('ignore')

try:
    import talib
    TALIB_AVAILABLE = True
except ImportError:
    TALIB_AVAILABLE = False
    print("Warning: TA-Lib not available. Some technical indicators will be skipped.")
    print("Install with: pip install TA-Lib")


class DataCleaner:
    def __init__(self, verbose=True):
        self.verbose = verbose
        self.cleaning_report = {}

    def log(self, message):
        """Print message if verbose mode is enabled"""
        if self.verbose:
            print(message)

    def validate_data_structure(self, df, symbol=None):
        """Validate that the dataframe has the expected structure"""
        self.log(f"Validating data structure for {symbol or 'data'}")

        required_columns = ['date', 'open', 'high', 'low', 'close', 'volume']
        missing_columns = [col for col in required_columns if col not in df.columns]

        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")

        # Check data types and convert if necessary
        df['date'] = pd.to_datetime(df['date'])

        # Convert price and volume columns to numeric, handling any string values
        price_columns = ['open', 'high', 'low', 'close']
        for col in price_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

        df['volume'] = pd.to_numeric(df['volume'], errors='coerce')

        # Sort by date
        df = df.sort_values('date').reset_index(drop=True)

        return df

    def check_data_quality(self, df, symbol=None):
        """Generate data quality report"""
        self.log(f"Checking data quality for {symbol or 'data'}")

        report = {
            'symbol': symbol,
            'total_rows': len(df),
            'date_range': (df['date'].min(), df['date'].max()),
            'missing_values': df.isnull().sum().to_dict(),
            'zero_values': (df[['open', 'high', 'low', 'close']] == 0).sum().to_dict(),
            'negative_values': (df[['open', 'high', 'low', 'close']] < 0).sum().to_dict()
        }

        # Check for OHLC consistency
        ohlc_issues = 0
        ohlc_issues += (df['high'] < df['low']).sum()  # High < Low
        ohlc_issues += (df['high'] < df['open']).sum()  # High < Open
        ohlc_issues += (df['high'] < df['close']).sum()  # High < Close
        ohlc_issues += (df['low'] > df['open']).sum()   # Low > Open
        ohlc_issues += (df['low'] > df['close']).sum()  # Low > Close

        report['ohlc_inconsistencies'] = ohlc_issues

        # Check for extreme price movements (>50% in one day)
        if len(df) > 1:
            returns = df['close'].pct_change(fill_method=None).abs()
            extreme_moves = (returns > 0.5).sum()
            report['extreme_price_moves'] = extreme_moves

        self.cleaning_report[symbol or 'data'] = report
        return report

    def handle_missing_data(self, df, method='interpolate'):
        """Handle missing values in the data"""
        self.log(f"Handling missing data using method: {method}")

        original_missing = df.isnull().sum().sum()

        if method == 'drop':
            df = df.dropna()
        elif method == 'interpolate':
            # Forward fill first, then interpolate only numeric columns, then backward fill
            df = df.ffill()
            # Only interpolate numeric columns
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            df[numeric_cols] = df[numeric_cols].interpolate(method='linear')
            df = df.bfill()
        elif method == 'ffill':
            df = df.ffill().bfill()  # Forward fill then backward fill for any remaining

        final_missing = df.isnull().sum().sum()
        self.log(f"Reduced missing values from {original_missing} to {final_missing}")

        return df

    def fix_ohlc_inconsistencies(self, df):
        """Fix OHLC data inconsistencies"""
        self.log("Fixing OHLC inconsistencies")

        # Work on a copy to avoid modifying original data
        df = df.copy()

        # Calculate max and min simultaneously to avoid dependency issues
        # Use skipna=True to handle NaN values properly
        ohlc_data = df[['open', 'high', 'low', 'close']]

        # Ensure High is the maximum of O,H,L,C (skip NaN values)
        df['high'] = ohlc_data.max(axis=1, skipna=True)

        # Ensure Low is the minimum of O,H,L,C (skip NaN values)
        df['low'] = ohlc_data.min(axis=1, skipna=True)

        return df

    def detect_outliers(self, df, method='iqr', threshold=3):
        """Detect outliers in price data"""
        self.log(f"Detecting outliers using {method} method")

        outlier_mask = pd.Series(False, index=df.index)

        for col in ['open', 'high', 'low', 'close']:
            if method == 'iqr':
                Q1 = df[col].quantile(0.25)
                Q3 = df[col].quantile(0.75)
                IQR = Q3 - Q1
                lower_bound = Q1 - 1.5 * IQR
                upper_bound = Q3 + 1.5 * IQR
                outlier_mask |= (df[col] < lower_bound) | (df[col] > upper_bound)

            elif method == 'zscore':
                # Calculate z-scores for non-null values
                non_null_mask = df[col].notna()
                z_scores = np.abs(stats.zscore(df[col].dropna()))
                # Create a boolean series with the same index as df
                col_outliers = pd.Series(False, index=df.index)
                col_outliers.loc[non_null_mask] = z_scores > threshold
                outlier_mask |= col_outliers

        # Also check for extreme daily returns
        if len(df) > 1:
            returns = df['close'].pct_change(fill_method=None).abs()
            extreme_returns = returns > 0.5  # >50% daily move
            outlier_mask |= extreme_returns

        self.log(f"Detected {outlier_mask.sum()} potential outliers")
        return outlier_mask

    def handle_outliers(self, df, method='cap', outlier_mask=None):
        """Handle outliers in the data"""
        if outlier_mask is None:
            outlier_mask = self.detect_outliers(df)

        self.log(f"Handling {outlier_mask.sum()} outliers using {method} method")

        if method == 'remove':
            df = df[~outlier_mask]
        elif method == 'cap':
            # Cap outliers at 95th/5th percentiles
            for col in ['open', 'high', 'low', 'close']:
                upper_cap = df[col].quantile(0.95)
                lower_cap = df[col].quantile(0.05)
                df.loc[outlier_mask, col] = df.loc[outlier_mask, col].clip(lower_cap, upper_cap)
        elif method == 'interpolate':
            # Replace outliers with interpolated values
            df_clean = df.copy()
            for col in ['open', 'high', 'low', 'close']:
                df_clean.loc[outlier_mask, col] = np.nan
            df = self.handle_missing_data(df_clean, method='interpolate')

        return df

    def add_basic_features(self, df):
        """Add basic derived features"""
        self.log("Adding basic derived features")

        # Price-based features
        df['price_range'] = df['high'] - df['low']
        df['price_change'] = df['close'] - df['open']
        df['price_change_pct'] = (df['close'] - df['open']) / df['open'] * 100

        # Daily returns
        df['returns'] = df['close'].pct_change() * 100
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1)) * 100

        # Volume features
        df['volume_change'] = df['volume'].pct_change() * 100
        df['volume_ma_20'] = df['volume'].rolling(window=20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma_20']

        # Volatility features
        df['volatility_5d'] = df['returns'].rolling(window=5).std()
        df['volatility_20d'] = df['returns'].rolling(window=20).std()

        return df

    def add_technical_indicators(self, df):
        """Add technical indicators using TA-Lib"""
        if not TALIB_AVAILABLE:
            self.log("Skipping technical indicators - TA-Lib not available")
            return df

        self.log("Adding technical indicators")

        try:
            # Moving Averages
            df['sma_10'] = talib.SMA(df['close'], timeperiod=10)
            df['sma_20'] = talib.SMA(df['close'], timeperiod=20)
            df['sma_50'] = talib.SMA(df['close'], timeperiod=50)
            df['ema_12'] = talib.EMA(df['close'], timeperiod=12)
            df['ema_26'] = talib.EMA(df['close'], timeperiod=26)

            # Bollinger Bands
            bb_upper, bb_middle, bb_lower = talib.BBANDS(df['close'])
            df['bb_upper'] = bb_upper
            df['bb_middle'] = bb_middle
            df['bb_lower'] = bb_lower
            df['bb_width'] = bb_upper - bb_lower
            df['bb_position'] = (df['close'] - bb_lower) / (bb_upper - bb_lower)

            # RSI
            df['rsi'] = talib.RSI(df['close'], timeperiod=14)

            # MACD
            macd, macdsignal, macdhist = talib.MACD(df['close'])
            df['macd'] = macd
            df['macd_signal'] = macdsignal
            df['macd_histogram'] = macdhist

            # Stochastic
            slowk, slowd = talib.STOCH(df['high'], df['low'], df['close'])
            df['stoch_k'] = slowk
            df['stoch_d'] = slowd

            # Average True Range
            df['atr'] = talib.ATR(df['high'], df['low'], df['close'], timeperiod=14)

            # Volume indicators
            df['ad_line'] = talib.AD(df['high'], df['low'], df['close'], df['volume'])
            df['obv'] = talib.OBV(df['close'], df['volume'])

        except Exception as e:
            self.log(f"Error adding technical indicators: {e}")

        return df

    def normalize_features(self, df, method='robust'):
        """Normalize numerical features"""
        self.log(f"Normalizing features using {method} method")

        # Features to normalize (exclude date and categorical)
        exclude_cols = ['date', 'symbol'] if 'symbol' in df.columns else ['date']
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        cols_to_normalize = [col for col in numeric_cols if col not in exclude_cols]

        if method == 'standard':
            scaler = StandardScaler()
        elif method == 'robust':
            scaler = RobustScaler()
        else:
            return df

        # Create normalized columns
        df_normalized = df.copy()

        # Handle infinite values before normalization
        df_clean = df[cols_to_normalize].replace([np.inf, -np.inf], np.nan)
        df_clean = df_clean.fillna(df_clean.median())

        normalized_data = scaler.fit_transform(df_clean)

        for i, col in enumerate(cols_to_normalize):
            df_normalized[f'{col}_normalized'] = normalized_data[:, i]

        return df_normalized

    def add_time_features(self, df):
        """Add time-based features"""
        self.log("Adding time-based features")

        df['year'] = df['date'].dt.year
        df['month'] = df['date'].dt.month
        df['day_of_week'] = df['date'].dt.dayofweek
        df['day_of_year'] = df['date'].dt.dayofyear
        df['quarter'] = df['date'].dt.quarter

        # Market timing features
        df['is_monday'] = (df['day_of_week'] == 0).astype(int)
        df['is_friday'] = (df['day_of_week'] == 4).astype(int)
        df['is_month_end'] = df['date'].dt.is_month_end.astype(int)
        df['is_quarter_end'] = df['date'].dt.is_quarter_end.astype(int)

        return df

    def calculate_custom_indicators(self, df, custom_indicators):
        """Calculate custom indicators defined by user"""
        self.log(f"Calculating {len(custom_indicators)} custom indicators")

        for indicator_name, indicator_config in custom_indicators.items():
            try:
                # Handle both explicit type specification and inferred types
                indicator_type = indicator_config.get('type', 'auto')

                if indicator_name == 'price_channels':
                    # Price channel indicator - specific handling
                    period = indicator_config.get('period', 14)
                    df['price_channel_high'] = df['high'].rolling(window=period).max()
                    df['price_channel_low'] = df['low'].rolling(window=period).min()
                    df['price_channel_mid'] = (df['price_channel_high'] + df['price_channel_low']) / 2

                elif indicator_name == 'volatility_ratio':
                    # Volatility ratio indicator - specific handling
                    short_period = indicator_config.get('short_period', 5)
                    long_period = indicator_config.get('long_period', 15)
                    short_vol = df['close'].rolling(window=short_period).std()
                    long_vol = df['close'].rolling(window=long_period).std()
                    df['volatility_ratio'] = short_vol / long_vol

                elif indicator_type == 'moving_average' or ('period' in indicator_config and indicator_type == 'auto'):
                    # Moving average indicator
                    window = indicator_config.get('period', indicator_config.get('window', 20))
                    column = indicator_config.get('column', 'close')
                    df[f'{indicator_name}_{window}'] = df[column].rolling(window=window).mean()

                elif indicator_type == 'ratio':
                    numerator = indicator_config.get('numerator', 'high')
                    denominator = indicator_config.get('denominator', 'low')
                    df[indicator_name] = df[numerator] / df[denominator]

                elif indicator_type == 'custom':
                    # For custom formulas, use eval with limited scope
                    formula = indicator_config.get('formula', '')
                    if formula:
                        df[indicator_name] = eval(formula, {"__builtins__": {}}, {"df": df, "np": np, "pd": pd})

                self.log(f"Added custom indicator: {indicator_name}")

            except Exception as e:
                self.log(f"Failed to calculate custom indicator {indicator_name}: {str(e)}")

        return df

    def clean_data(self, df, symbol=None, config=None):
        """Main data cleaning pipeline"""
        if config is None:
            config = {
                'handle_missing': 'interpolate',
                'handle_outliers': 'cap',
                'add_features': True,
                'add_technical': True,
                'normalize': 'robust',
                'add_time': True
            }

        self.log(f"Starting data cleaning pipeline for {symbol or 'data'}")

        # 1. Validate structure
        df = self.validate_data_structure(df, symbol)

        # 2. Check data quality
        self.check_data_quality(df, symbol)

        # 3. Handle missing data
        if config['handle_missing']:
            df = self.handle_missing_data(df, config['handle_missing'])

        # 4. Fix OHLC inconsistencies
        df = self.fix_ohlc_inconsistencies(df)

        # 5. Handle outliers
        if config['handle_outliers']:
            df = self.handle_outliers(df, config['handle_outliers'])

        # 6. Add derived features
        if config['add_features']:
            df = self.add_basic_features(df)

        # 7. Add technical indicators
        if config['add_technical']:
            df = self.add_technical_indicators(df)

        # 8. Add time features
        if config['add_time']:
            df = self.add_time_features(df)

        # 9. Normalize features
        if config['normalize']:
            df = self.normalize_features(df, config['normalize'])

        # Final quality check
        final_report = self.check_data_quality(df, f"{symbol}_cleaned")

        self.log(f"Cleaning completed. Final shape: {df.shape}")
        return df

    def clean_file(self, file_path, output_dir=None, config=None):
        """Clean a single CSV file"""
        self.log(f"Processing file: {file_path}")

        # Read data
        df = pd.read_csv(file_path)

        # Extract symbol from filename or dataframe
        symbol = None
        if 'symbol' in df.columns:
            symbol = df['symbol'].iloc[0]
        else:
            # Try to extract from filename
            filename = os.path.basename(file_path)
            parts = filename.replace('.csv', '').split('_')
            for part in parts:
                if part.isupper() and len(part) <= 5:  # Likely a stock symbol
                    symbol = part
                    break

        # Clean data
        df_clean = self.clean_data(df, symbol, config)

        # Save cleaned data
        if output_dir is None:
            output_dir = os.path.dirname(file_path)

        output_filename = f"cleaned_{os.path.basename(file_path)}"
        output_path = os.path.join(output_dir, output_filename)

        df_clean.to_csv(output_path, index=False)
        self.log(f"Saved cleaned data to: {output_path}")

        return df_clean, output_path

    def clean_directory(self, directory_path, pattern="*.csv", output_dir=None, config=None):
        """Clean all CSV files in a directory"""
        self.log(f"Processing directory: {directory_path}")

        # Find all CSV files
        search_pattern = os.path.join(directory_path, pattern)
        files = glob.glob(search_pattern)

        if not files:
            self.log(f"No files found matching pattern: {pattern}")
            return

        results = {}

        for file_path in files:
            try:
                df_clean, output_path = self.clean_file(file_path, output_dir, config)
                results[file_path] = {
                    'cleaned_data': df_clean,
                    'output_path': output_path,
                    'success': True
                }
            except Exception as e:
                self.log(f"Error processing {file_path}: {e}")
                results[file_path] = {
                    'error': str(e),
                    'success': False
                }

        return results

    def generate_cleaning_report(self, output_path=None):
        """Generate a comprehensive cleaning report"""
        if output_path is None:
            output_path = f"cleaning_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

        with open(output_path, 'w') as f:
            f.write("DATA CLEANING REPORT\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            for symbol, report in self.cleaning_report.items():
                f.write(f"Symbol: {symbol}\n")
                f.write("-" * 30 + "\n")
                f.write(f"Total rows: {report['total_rows']}\n")
                f.write(f"Date range: {report['date_range'][0]} to {report['date_range'][1]}\n")
                f.write(f"Missing values: {sum(report['missing_values'].values())}\n")
                f.write(f"Zero values: {sum(report['zero_values'].values())}\n")
                f.write(f"Negative values: {sum(report['negative_values'].values())}\n")
                f.write(f"OHLC inconsistencies: {report['ohlc_inconsistencies']}\n")
                if 'extreme_price_moves' in report:
                    f.write(f"Extreme price moves: {report['extreme_price_moves']}\n")
                f.write("\n")

        self.log(f"Cleaning report saved to: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Clean IBKR historical data')
    parser.add_argument('input', help='Input CSV file or directory path')
    parser.add_argument('--output', '-o', help='Output directory')
    parser.add_argument('--directory', '-d', action='store_true', help='Process entire directory')
    parser.add_argument('--pattern', default='*.csv', help='File pattern for directory processing')
    parser.add_argument('--no-technical', action='store_true', help='Skip technical indicators')
    parser.add_argument('--no-normalize', action='store_true', help='Skip normalization')
    parser.add_argument('--outlier-method', default='cap', choices=['cap', 'remove', 'interpolate'],
                        help='Outlier handling method')
    parser.add_argument('--missing-method', default='interpolate', choices=['interpolate', 'ffill', 'drop'],
                        help='Missing data handling method')

    args = parser.parse_args()

    # Configure cleaning options
    config = {
        'handle_missing': args.missing_method,
        'handle_outliers': args.outlier_method,
        'add_features': True,
        'add_technical': not args.no_technical,
        'normalize': None if args.no_normalize else 'robust',
        'add_time': True
    }

    # Initialize cleaner
    cleaner = DataCleaner(verbose=True)

    try:
        if args.directory or os.path.isdir(args.input):
            # Process directory
            results = cleaner.clean_directory(args.input, args.pattern, args.output, config)
            print(f"\nProcessed {len(results)} files")
            successful = sum(1 for r in results.values() if r['success'])
            print(f"Successful: {successful}, Failed: {len(results) - successful}")
        else:
            # Process single file
            df_clean, output_path = cleaner.clean_file(args.input, args.output, config)
            print(f"\nCleaning completed successfully")
            print(f"Output saved to: {output_path}")
            print(f"Final data shape: {df_clean.shape}")

        # Generate report
        cleaner.generate_cleaning_report()

    except Exception as e:
        print(f"Error: {e}")
        return 1

    return 0


if __name__ == "__main__":
    exit(main())