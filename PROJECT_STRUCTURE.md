# IBKR Data Toolkit - Project Structure

## 📁 Organized Directory Layout

```
ibkr-data-toolkit/
│
├── 📋 Core Files
│   ├── README.md                    # Main project documentation
│   ├── requirements.txt             # Python dependencies
│   ├── setup.py                     # Package setup (setuptools)
│   ├── pyproject.toml              # Modern package configuration
│   ├── MANIFEST.in                 # Package manifest
│   └── .gitignore                  # Git ignore rules
│
├── 📜 Scripts (Main Executables)
│   ├── main.py                     # 🚀 Main pipeline orchestrator
│   └── run_example.py              # 🎯 Simple example runner
│
├── 🛠️ Tools (Utilities & Testing)
│   ├── test_paths.py               # Path testing (comprehensive)
│   └── test_paths_simple.py        # Path testing (basic)
│
├── 🏗️ Source Code
│   └── src/
│       └── ibkr_data_toolkit/
│           ├── __init__.py
│           ├── data_fetcher/        # IBKR API data fetching
│           │   ├── __init__.py
│           │   └── fetcher.py
│           ├── data_cleaner/        # Data cleaning & validation
│           │   ├── __init__.py
│           │   └── cleaner.py
│           ├── indicator_calculators/ # Technical indicators
│           │   ├── __init__.py
│           │   ├── calculator.py    # 60+ indicators
│           │   ├── visualizer.py    # Professional charts
│           │   └── batch_processor.py # Multi-symbol processing
│           └── utils/               # Utilities & configuration
│               ├── __init__.py
│               └── config.py
│
├── ⚙️ Configuration
│   └── config/
│       └── config.yaml             # Pipeline configuration
│
├── 📊 Data Directories
│   ├── data/
│   │   ├── raw/                    # Raw IBKR data
│   │   ├── cleaned/                # Cleaned & validated data
│   │   ├── processed/              # Data with indicators
│   │   └── archives/               # Archived data files
│   ├── visualizations/             # Generated charts
│   ├── reports/                    # Analysis reports
│   └── logs/                       # Execution logs
│
├── 📚 Documentation
│   ├── docs/
│   │   ├── QUICKSTART.md           # Quick start guide
│   │   ├── development/            # Development docs
│   │   │   └── PATH_FIXES.md       # Path handling fixes
│   │   └── api/                    # API documentation
│   └── examples/                   # Usage examples
│       ├── basic_usage.py
│       ├── advanced_cleaning.py
│       └── indicator_calculation_example.py
│
└── 🧪 Testing
    └── tests/                      # Unit tests (future)
```

## 🚀 How to Use

### Quick Start
```bash
# Run the complete pipeline
python scripts/main.py --quick

# Test path configuration
python tools/test_paths_simple.py

# Run simple example
python scripts/run_example.py
```

### Main Scripts
- **`scripts/main.py`** - Complete pipeline (fetch → clean → indicators → visualizations)
- **`scripts/run_example.py`** - Interactive beginner-friendly example

### Tools & Testing
- **`tools/test_paths_simple.py`** - Verify project setup
- **`tools/test_paths.py`** - Comprehensive path testing

## 📂 Data Flow

```
1. IBKR API → data/raw/           (Raw market data)
2. data/raw/ → data/cleaned/      (Cleaned & validated)
3. data/cleaned/ → data/processed/ (60+ indicators added)
4. data/processed/ → visualizations/ (Charts & analysis)
5. All steps → reports/           (Detailed reports)
6. All steps → logs/              (Execution logs)
```

## 🔧 Configuration

- **`config/config.yaml`** - Main configuration file
- **Environment-specific settings** - IBKR connection, data processing options
- **Customizable pipelines** - Enable/disable specific steps

## 📦 Package Structure

The toolkit is organized as a proper Python package:
- **Importable modules** - `from ibkr_data_toolkit import IBKRDataFetcher`
- **Entry points** - Console scripts for CLI usage
- **Extensible design** - Easy to add new indicators or data sources

## 🧹 Clean Organization Benefits

1. **Clear separation** - Scripts, tools, source code, data, docs
2. **Professional structure** - Follows Python packaging standards
3. **Easy navigation** - Logical directory hierarchy
4. **Scalable** - Room for growth and additional features
5. **Maintainable** - Clean imports and dependencies

## 🔄 Migration from Old Structure

**Old (messy):**
```
├── main.py (root)
├── run_example.py (root)
├── test_*.py (root)
├── random files everywhere
└── data mixed with code
```

**New (organized):**
```
├── scripts/ (executables)
├── tools/ (utilities)
├── src/ (source code)
├── docs/ (documentation)
├── data/ (organized by type)
└── config/ (configuration)
```

## 📝 Path Handling

All scripts now use **absolute path resolution**:
- Scripts automatically find project root
- Works from any working directory
- Consistent file placement
- No more "file not found" errors

## 🎯 Best Practices Implemented

1. **Separation of concerns** - Each directory has a specific purpose
2. **Standard Python packaging** - setup.py, pyproject.toml, src/ layout
3. **Documentation organization** - User guides vs development docs
4. **Data lifecycle management** - Raw → processed with archives
5. **Tool separation** - Main scripts vs testing utilities

This organized structure makes the project professional, maintainable, and easy to navigate! 🚀