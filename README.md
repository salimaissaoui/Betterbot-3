# IBKR Data Toolkit

A comprehensive Python toolkit for fetching, cleaning, and preparing Interactive Brokers (IBKR) historical stock data for analysis and modeling.

## Features

### 📊 Data Fetching
- Connect to TWS/IB Gateway via API
- Fetch delayed historical data for stocks
- Support for multiple timeframes and bar sizes
- Batch processing for multiple symbols
- Automatic CSV export with timestamps

### 🧹 Data Cleaning
- Comprehensive data validation and quality checks
- Missing data handling (interpolation, forward/backward fill)
- Outlier detection and correction (IQR, Z-score methods)
- OHLC consistency validation and fixing
- Data type conversion and formatting

### 📈 Feature Engineering
- **Basic Features**: Price ranges, returns, volatility, volume ratios
- **Technical Indicators**: SMA, EMA, Bollinger Bands, RSI, MACD, Stochastic, ATR, OBV
- **Time Features**: Day of week, month, quarter, market timing indicators
- **Normalization**: Standard and robust scaling options

### 📋 Quality Reporting
- Detailed data quality assessment reports
- Cleaning operation logs
- Before/after comparison statistics
- Error detection and handling summaries

## Installation

### Prerequisites
- Python 3.8+
- TWS (Trader Workstation) or IB Gateway running
- API connections enabled in TWS/Gateway

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Optional: Install TA-Lib for Technical Indicators
```bash
# On Windows
conda install -c conda-forge ta-lib

# On macOS
brew install ta-lib
pip install TA-Lib

# On Linux
sudo apt-get install libta-lib-dev
pip install TA-Lib
```

## 🚀 Quick Start

### One-Command Pipeline
```bash
# Run complete pipeline (fetch → clean → indicators → visualizations)
python scripts/main.py --quick

# Custom symbols and timeframe
python scripts/main.py --symbols AAPL MSFT NVDA --duration "1 M"

# Test your setup
python tools/test_paths_simple.py
```

### Interactive Example
```bash
# Beginner-friendly guided example
python scripts/run_example.py
```

### Python API Usage
```python
from src.ibkr_data_toolkit import IBKRDataFetcher, DataCleaner, IndicatorCalculator

# 1. Fetch data
fetcher = IBKRDataFetcher(host='127.0.0.1', port=7497, client_id=1)
fetcher.connect()
data = fetcher.fetch_historical_data('AAPL', duration='3 M', bar_size='1 day')
fetcher.disconnect()

# 2. Clean data
cleaner = DataCleaner(verbose=True)
df_clean = cleaner.clean_data(data, symbol='AAPL')

# 3. Calculate indicators
calculator = IndicatorCalculator(use_talib=True)
df_with_indicators = calculator.calculate_all_indicators(df_clean)
# Now you have 60+ technical indicators!
```

## 📁 Project Structure

```
ibkr-data-toolkit/
├── 📜 scripts/                     # Main executables
│   ├── main.py                     # 🚀 Complete pipeline
│   └── run_example.py              # 🎯 Interactive example
├── 🛠️ tools/                       # Testing & utilities
│   ├── test_paths_simple.py        # Setup verification
│   └── test_paths.py               # Comprehensive testing
├── 🏗️ src/ibkr_data_toolkit/       # Core toolkit
│   ├── data_fetcher/               # IBKR API integration
│   ├── data_cleaner/               # Data cleaning & validation
│   ├── indicator_calculators/      # 60+ technical indicators
│   └── utils/                      # Configuration & helpers
├── 📊 data/                        # Data organization
│   ├── raw/                        # Raw IBKR data
│   ├── cleaned/                    # Validated data
│   ├── processed/                  # Data + indicators
│   └── archives/                   # Historical backups
├── 📈 visualizations/              # Generated charts
├── 📋 reports/                     # Analysis reports
├── 📚 docs/                        # Documentation
├── ⚙️ config/                      # Configuration files
└── 🧪 examples/                    # Usage examples
```

**See [PROJECT_STRUCTURE.md](PROJECT_STRUCTURE.md) for detailed organization.**

## Configuration

Edit `config/config.yaml` to customize:
- IBKR connection settings (host, port, client_id)
- Default symbols and timeframes
- Data cleaning parameters
- Technical indicator settings
- File paths and logging options

## Requirements

### Python Packages
- `ib_insync>=0.9.86` - IBKR API connectivity
- `pandas>=1.5.0` - Data manipulation
- `numpy>=1.21.0` - Numerical computing
- `scipy>=1.9.0` - Statistical functions
- `scikit-learn>=1.1.0` - Machine learning utilities
- `TA-Lib>=0.4.24` - Technical analysis (optional)

### IBKR Setup
1. Install and run TWS or IB Gateway
2. Enable API connections:
   - In TWS: File → Global Configuration → API → Settings
   - Check "Enable ActiveX and Socket Clients"
   - Set Socket port (default: 7497 for live, 7496 for paper)
3. Ensure your account has market data permissions for delayed data

## Usage Examples

### Advanced Data Fetching
```python
# Custom timeframes and settings
data = fetcher.fetch_historical_data(
    symbol='TSLA',
    duration='6 M',
    bar_size='1 hour',
    what_to_show='MIDPOINT',
    exchange='NASDAQ'
)

# Multiple symbols with custom settings
symbols = ['SPY', 'QQQ', 'IWM']
etf_data = fetcher.fetch_multiple_symbols(
    symbols,
    duration='1 Y',
    bar_size='1 day'
)
```

### Advanced Data Cleaning
```python
# Custom cleaning configuration
config = {
    'handle_missing': 'interpolate',
    'handle_outliers': 'cap',
    'add_features': True,
    'add_technical': True,
    'normalize': 'robust',
    'add_time': True
}

# Clean with custom settings
df_clean = cleaner.clean_data(df, symbol='AAPL', config=config)

# Outlier detection only
outliers = cleaner.detect_outliers(df, method='iqr')
print(f"Found {outliers.sum()} outliers")
```

## Data Output

### Raw Data Columns
- `date` - Trading date
- `open` - Opening price
- `high` - High price
- `low` - Low price
- `close` - Closing price
- `volume` - Trading volume

### Cleaned Data (40+ Features)
- **Price Features**: price_range, price_change, returns, log_returns
- **Volume Features**: volume_change, volume_ratio, volume_ma_20
- **Volatility**: volatility_5d, volatility_20d
- **Technical Indicators**: SMA/EMA, Bollinger Bands, RSI, MACD, Stochastic, ATR
- **Time Features**: year, month, day_of_week, is_monday, is_quarter_end
- **Normalized Features**: All numerical features with _normalized suffix

## Troubleshooting

### Common Issues

1. **Connection Failed**
   - Ensure TWS/Gateway is running
   - Check API settings are enabled
   - Verify correct port number
   - Check firewall settings

2. **No Data Received**
   - Verify symbol exists and is tradeable
   - Check market data permissions
   - Ensure correct exchange specified

3. **TA-Lib Import Error**
   - Install TA-Lib system dependency first
   - Use conda for easier installation on Windows

4. **Memory Issues with Large Datasets**
   - Process data in smaller batches
   - Use chunking for large time ranges
   - Consider using Dask for very large datasets

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Disclaimer

This tool is for educational and research purposes. Always verify data accuracy and ensure compliance with your broker's terms of service and applicable regulations when using market data.