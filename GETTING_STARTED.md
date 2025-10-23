# Getting Started with IBKR Data Toolkit

## 🎯 Choose Your Path

### 🚀 **Option 1: Complete Pipeline (Recommended)**
**One command does everything: fetch → clean → indicators → charts**

```bash
# Quick demo (5 days of AAPL data)
python scripts/main.py --quick

# Default run (3 months of 5 major stocks)
python scripts/main.py

# Custom symbols and timeframe
python scripts/main.py --symbols AAPL MSFT NVDA --duration "6 M"
```

**What you get:** Raw data, cleaned data, 60+ indicators, professional charts, detailed reports.

---

### 🎯 **Option 2: Interactive Learning**
**Perfect for beginners - guided step-by-step**

```bash
python scripts/run_example.py
```

**What happens:** Interactive prompts, explanations, safe testing environment.

---

### 🛠️ **Option 3: Python API**
**For developers who want programmatic control**

```python
from src.ibkr_data_toolkit import IBKRDataFetcher, DataCleaner, IndicatorCalculator

# Your custom pipeline here
fetcher = IBKRDataFetcher()
# ... custom logic
```

---

## 📋 Prerequisites Checklist

### ✅ **1. TWS/Gateway Setup**
- [ ] TWS or IB Gateway installed and running
- [ ] API connections enabled (File → Global Configuration → API → Settings)
- [ ] Correct port configured (7497 for live, 7496 for paper)
- [ ] "Enable ActiveX and Socket Clients" checked

### ✅ **2. Python Environment**
- [ ] Python 3.8+ installed
- [ ] Dependencies installed: `pip install -r requirements.txt`
- [ ] TA-Lib installed (optional but recommended)

### ✅ **3. Project Setup**
- [ ] Project downloaded/cloned
- [ ] Test setup: `python tools/test_paths_simple.py`

---

## 🧪 **Test Your Setup**

```bash
# 1. Verify project structure
python tools/test_paths_simple.py

# 2. Test IBKR connection (quick)
python scripts/main.py --quick

# 3. Explore results
# Check: data/, visualizations/, reports/ directories
```

---

## 📊 **What You'll Get**

### **Data Files:**
- **`data/raw/`** - Historical OHLC + Volume from IBKR
- **`data/cleaned/`** - Validated, gap-filled, outlier-handled data
- **`data/processed/`** - Data enriched with 60+ technical indicators

### **Visualizations:**
- **`visualizations/`** - Professional multi-panel charts
  - Price charts with moving averages and Bollinger Bands
  - Momentum indicators (RSI, MACD, Stochastic)
  - Volume analysis (OBV, A/D Line)
  - Signal detection charts

### **Reports:**
- **`reports/`** - Detailed analysis and logs
  - Pipeline execution reports
  - Data quality assessments
  - Performance comparisons across symbols

---

## 🎛️ **Customization Options**

### **Command Line:**
```bash
# Specific symbols
python scripts/main.py --symbols AAPL MSFT GOOGL

# Different timeframes
python scripts/main.py --duration "1 Y" --bar-size "1 hour"

# Skip certain steps
python scripts/main.py --skip-fetch --no-viz

# Use custom config
python scripts/main.py --config config/custom.yaml
```

### **Configuration File:**
Edit `config/config.yaml` for:
- Default symbols and timeframes
- Data cleaning parameters
- Technical indicator settings
- Output preferences

---

## 🚨 **Troubleshooting**

### **Connection Issues:**
```
❌ Failed to connect to IBKR
```
**Solutions:**
1. Ensure TWS/Gateway is running
2. Check API settings are enabled
3. Verify port number (7497/7496)
4. Try paper trading port first

### **No Data Received:**
```
⚠️ No data received for SYMBOL
```
**Solutions:**
1. Check symbol is valid (try 'AAPL' first)
2. Verify market data permissions
3. Try different exchange: `--exchange NASDAQ`

### **Import Errors:**
```
❌ ModuleNotFoundError: No module named 'matplotlib'
```
**Solution:**
```bash
pip install -r requirements.txt
# For TA-Lib: conda install -c conda-forge ta-lib
```

---

## 🎓 **Learning Path**

### **Beginner:**
1. Run `python scripts/run_example.py` (interactive)
2. Try `python scripts/main.py --quick` (automated)
3. Explore generated files in `data/` and `visualizations/`

### **Intermediate:**
1. Run full pipeline: `python scripts/main.py`
2. Customize symbols and timeframes
3. Modify `config/config.yaml` for your preferences
4. Explore the 60+ technical indicators

### **Advanced:**
1. Use Python API for custom workflows
2. Extend indicator calculations
3. Build custom visualizations
4. Integrate with trading strategies

---

## 📈 **What's Next?**

After running the pipeline, you'll have:
- **Analysis-ready data** with technical indicators
- **Professional charts** for visual analysis
- **Quality reports** for data validation
- **Clean structure** for further development

**Recommended next steps:**
1. Examine the generated visualizations
2. Review the technical indicators in `data/processed/`
3. Read the quality reports in `reports/`
4. Customize for your specific needs

---

## 💡 **Pro Tips**

1. **Start small:** Use `--quick` for testing before processing large datasets
2. **Regular updates:** Run daily with `--duration "1 D"` for fresh data
3. **Multiple timeframes:** Combine daily and hourly data for different strategies
4. **Custom symbols:** Add your watchlist to `config/config.yaml`
5. **Automation:** Schedule the pipeline to run automatically

Happy analyzing! 🚀📊