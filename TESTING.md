# IBKR Data Toolkit - Testing Guide

## Overview

Comprehensive unit testing suite for the IBKR Data Toolkit project, covering all major functionality including data fetching, cleaning, indicator calculations, and pipeline integration.

## Test Structure

```
tests/
├── conftest.py              # Test fixtures and configuration
├── pytest.ini              # Pytest configuration
├── test_runner.py           # Test execution script
├── unit/                    # Unit tests
│   ├── test_data_fetcher.py
│   ├── test_data_cleaner.py
│   ├── test_indicator_calculator.py
│   ├── test_batch_processor.py
│   └── test_utils_config.py
└── integration/             # Integration tests
    └── test_pipeline_integration.py
```

## Running Tests

### Prerequisites
```bash
pip install pytest pytest-cov pytest-mock pytest-xdist
```

### Test Execution Options

1. **Run All Tests**
   ```bash
   python tests/test_runner.py
   ```

2. **Run Unit Tests Only**
   ```bash
   python tests/test_runner.py --unit
   ```

3. **Run Integration Tests**
   ```bash
   python tests/test_runner.py --integration
   ```

4. **Run Fast Tests (Exclude Slow/Network Tests)**
   ```bash
   python tests/test_runner.py --fast
   ```

5. **Run with Coverage Report**
   ```bash
   python tests/test_runner.py --coverage
   ```

6. **Run Tests in Parallel**
   ```bash
   python tests/test_runner.py --parallel
   ```

7. **Run Specific Module Tests**
   ```bash
   python tests/test_runner.py --module data_fetcher
   ```

8. **Check Test Environment**
   ```bash
   python tests/test_runner.py --check
   ```

9. **List Available Tests**
   ```bash
   python tests/test_runner.py --list
   ```

10. **Generate Comprehensive Report**
    ```bash
    python tests/test_runner.py --report
    ```

## Test Coverage

### Unit Tests (117 tests)

- **Data Fetcher Module** (35 tests)
  - IBKR connection management
  - Historical data fetching
  - Symbol validation
  - Error handling
  - File operations

- **Data Cleaner Module** (30 tests)
  - Data validation and structure
  - Missing data handling
  - Outlier detection and treatment
  - Feature engineering
  - File processing

- **Indicator Calculator Module** (28 tests)
  - Technical indicator calculations
  - Moving averages, RSI, MACD, etc.
  - Trading signal generation
  - Custom indicators
  - Error handling

- **Batch Processor Module** (23 tests)
  - Multi-file processing
  - Parallel execution
  - Visualization creation
  - Report generation
  - Performance analysis

- **Configuration Utils** (18 tests)
  - YAML configuration loading
  - Configuration validation
  - Environment handling
  - Type checking

### Integration Tests (18 tests)

- **Pipeline Integration**
  - End-to-end pipeline execution
  - Step-by-step validation
  - Error recovery
  - Data flow verification
  - Configuration override

## Test Fixtures

- `sample_ohlcv_data`: Clean OHLCV data for testing
- `sample_ohlcv_data_with_issues`: Data with quality issues
- `sample_cleaned_data`: Cleaned data with basic features
- `sample_indicators_data`: Data with calculated indicators
- `mock_ib_connection`: Mock Interactive Brokers connection
- `mock_talib`: Mock TA-Lib functions
- `temp_directory`: Temporary directory for file tests

## Mock Objects

- **MockTALib**: Comprehensive mock for TA-Lib library functions
- **MockIB**: Mock Interactive Brokers connection
- **Mock file operations**: Temporary files and directories

## Test Markers

- `unit`: Unit tests
- `integration`: Integration tests
- `slow`: Slow running tests
- `network`: Tests requiring network access
- `ibkr`: Tests requiring IBKR connection
- `smoke`: Basic functionality tests

## Configuration

The test suite uses `pytest.ini` for configuration:
- Coverage reporting enabled
- HTML coverage reports
- Test markers defined
- Warning filters configured

## Notes

- Virtual environment automatically detected
- Test isolation with temporary directories
- Comprehensive error handling
- Parallel execution support
- Detailed reporting capabilities

## Known Issues

- Some visualization tests may fail without display
- Network tests require internet connection
- IBKR tests require active connection
- Platform-specific path handling