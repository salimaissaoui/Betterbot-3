# IBKR Data Toolkit - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites
1. **TWS or IB Gateway running** with API connections enabled
2. **Python 3.8+** installed
3. **Market data permissions** (delayed data works fine)

### Step 1: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 2: Quick Demo Run
```bash
python main.py --quick
```
This fetches 5 days of AAPL data, cleans it, calculates 60+ indicators, and creates visualizations!

## 📋 Basic Usage

### Default Run (3 months of data for 5 major stocks)
```bash
python main.py
```

### Custom Symbols
```bash
python main.py --symbols AAPL MSFT GOOGL TSLA NVDA
```

### Quick Test with Minimal Data
```bash
python main.py --symbols AAPL --duration "5 D"
```

### Skip Data Fetching (use existing data)
```bash
python main.py --skip-fetch
```

## 🔧 TWS/Gateway Setup

### Enable API in TWS
1. **File** → **Global Configuration** → **API** → **Settings**
2. ✅ Check "Enable ActiveX and Socket Clients"
3. ✅ Check "Allow connections from localhost only"
4. Set **Socket port**: `7497` (live) or `7496` (paper)
5. Click **OK** and restart TWS

### Port Configuration
- **TWS Live**: 7497
- **TWS Paper**: 7496
- **Gateway Live**: 4001
- **Gateway Paper**: 4002

## 📊 What You Get

### Raw Data (`data/raw/`)
- Historical OHLC + Volume data
- CSV format with timestamps

### Cleaned Data (`data/cleaned/`)
- Validated and cleaned data
- Missing values handled
- Outliers processed

### Indicators (`data/processed/`)
- 60+ technical indicators
- **Trend**: SMA, EMA, MACD, ADX
- **Momentum**: RSI, Stochastic, Williams %R
- **Volatility**: Bollinger Bands, ATR, Keltner
- **Volume**: OBV, A/D Line, VWAP
- **Signals**: Buy/Sell alerts

### Visualizations (`visualizations/`)
- Comprehensive charts
- Momentum indicators
- Volatility analysis
- Volume analysis

### Reports (`reports/`)
- Pipeline execution report
- Data quality assessment
- Cleaning operation logs
- Performance comparison

## 🎯 Example Workflows

### 1. Daily Update
```bash
# Fetch latest data and update indicators
python main.py --duration "1 D"
```

### 2. Historical Analysis
```bash
# Get 1 year of data for detailed analysis
python main.py --symbols SPY QQQ IWM --duration "1 Y"
```

### 3. Intraday Analysis
```bash
# Hourly data for day trading
python main.py --duration "5 D" --bar-size "1 hour"
```

### 4. Crypto or Forex
```bash
# Bitcoin analysis (if your account has crypto permissions)
python main.py --symbols BTC
```

## 🔍 File Structure After Running

```
ibkr-data-toolkit/
├── data/
│   ├── raw/                    # 📥 Raw IBKR data
│   ├── cleaned/                # 🧹 Cleaned data
│   └── processed/              # 📊 Data with indicators
├── visualizations/             # 📈 Charts and plots
├── reports/                    # 📋 Analysis reports
└── logs/                       # 🗂️ Execution logs
```

## ⚙️ Configuration

Create `config/custom.yaml` to customize:

```yaml
ibkr:
  host: "127.0.0.1"
  port: 7497
  client_id: 1

data_fetching:
  default_symbols: ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN"]
  default_duration: "3 M"
  default_bar_size: "1 day"

data_cleaning:
  handle_outliers: "cap"  # cap, remove, interpolate
  add_technical: true
  normalize: "robust"
```

Then run:
```bash
python main.py --config config/custom.yaml
```

## 🛠️ Troubleshooting

### Connection Issues
```
❌ Failed to connect to IBKR
```
**Solution**:
1. Ensure TWS/Gateway is running
2. Check API settings are enabled
3. Verify correct port number
4. Try: `python main.py --quick` for testing

### No Data Received
```
⚠️ No data received for SYMBOL
```
**Solution**:
1. Check symbol is valid and tradeable
2. Verify market data permissions
3. Try different exchange: `--exchange NASDAQ`

### Memory Issues
```
❌ Memory error during processing
```
**Solution**:
1. Use shorter duration: `--duration "1 M"`
2. Process fewer symbols at once
3. Use `--no-viz` to skip visualizations

### TA-Lib Issues
```
❌ TA-Lib import error
```
**Solution**:
```bash
# Windows (easiest)
conda install -c conda-forge ta-lib

# macOS
brew install ta-lib
pip install TA-Lib

# Linux
sudo apt-get install libta-lib-dev
pip install TA-Lib
```

## 📞 Getting Help

### Check Logs
```bash
# View latest log
cat logs/pipeline_*.log | tail -50
```

### Validate Setup
```bash
# Test connection only
python -c "from src.ibkr_data_toolkit import IBKRDataFetcher; f=IBKRDataFetcher(); print('✅ Setup OK' if f.connect() else '❌ Connection failed')"
```

### Common Commands
```bash
# Quick test
python main.py --quick

# Minimal fetch
python main.py --symbols AAPL --duration "1 D" --no-viz

# Clean existing data only
python main.py --skip-fetch --symbols AAPL

# Full analysis with custom timeframe
python main.py --duration "6 M" --bar-size "1 day"
```

## 🎯 Next Steps

1. **Explore Data**: Check `data/processed/` for indicator-rich datasets
2. **View Charts**: Open `visualizations/` for technical analysis charts
3. **Read Reports**: Check `reports/` for detailed analysis
4. **Customize**: Edit `config/config.yaml` for your preferences
5. **Integrate**: Use the processed data in your trading/analysis workflows

Happy analyzing! 📈