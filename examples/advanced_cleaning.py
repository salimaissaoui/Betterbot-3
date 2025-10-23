#!/usr/bin/env python3
"""
Advanced Data Cleaning Example

Demonstrates advanced cleaning options and custom configurations.
"""

import sys
import os
import pandas as pd

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ibkr_data_toolkit import DataCleaner


def main():
    print("Advanced Data Cleaning Example")
    print("=" * 40)

    # Load sample data (assuming it exists)
    raw_data_path = "../data/raw/"

    # Check if raw data exists
    if not os.path.exists(raw_data_path):
        print(f"No raw data found in {raw_data_path}")
        print("Please run basic_usage.py first to generate sample data.")
        return

    # Initialize cleaner
    cleaner = DataCleaner(verbose=True)

    # Custom cleaning configuration
    aggressive_config = {
        'handle_missing': 'interpolate',
        'handle_outliers': 'remove',  # Remove outliers instead of capping
        'add_features': True,
        'add_technical': True,
        'normalize': 'standard',  # Standard normalization
        'add_time': True
    }

    conservative_config = {
        'handle_missing': 'ffill',
        'handle_outliers': 'cap',  # Cap outliers
        'add_features': True,
        'add_technical': False,  # Skip technical indicators
        'normalize': None,  # No normalization
        'add_time': False
    }

    # Process directory with different configurations
    print("\n1. Aggressive Cleaning (removes outliers, full features)")
    aggressive_results = cleaner.clean_directory(
        raw_data_path,
        output_dir="../data/processed/aggressive/",
        config=aggressive_config
    )

    print("\n2. Conservative Cleaning (caps outliers, basic features)")
    conservative_results = cleaner.clean_directory(
        raw_data_path,
        output_dir="../data/processed/conservative/",
        config=conservative_config
    )

    # Custom outlier analysis
    print("\n3. Custom Outlier Analysis")
    for file_path in os.listdir(raw_data_path):
        if file_path.endswith('.csv'):
            print(f"\nAnalyzing {file_path}:")
            df = pd.read_csv(os.path.join(raw_data_path, file_path))

            # Validate and prepare data
            df = cleaner.validate_data_structure(df)

            # Detect outliers with different methods
            iqr_outliers = cleaner.detect_outliers(df, method='iqr')
            zscore_outliers = cleaner.detect_outliers(df, method='zscore', threshold=2)

            print(f"  IQR outliers: {iqr_outliers.sum()}")
            print(f"  Z-score outliers (threshold=2): {zscore_outliers.sum()}")

            # Quality check
            quality_report = cleaner.check_data_quality(df, file_path.replace('.csv', ''))
            print(f"  Missing values: {sum(quality_report['missing_values'].values())}")
            print(f"  OHLC inconsistencies: {quality_report['ohlc_inconsistencies']}")

    # Generate comprehensive report
    cleaner.generate_cleaning_report("../reports/advanced_cleaning_report.txt")

    print("\n4. Comparison Summary")
    print("-" * 30)

    # Compare results
    for symbol in ['AAPL', 'MSFT', 'GOOGL']:  # Assuming these symbols
        aggressive_file = f"../data/processed/aggressive/cleaned_example_data_{symbol}_*.csv"
        conservative_file = f"../data/processed/conservative/cleaned_example_data_{symbol}_*.csv"

        # You would load and compare the files here
        print(f"{symbol}:")
        print(f"  Aggressive cleaning: More features, fewer rows (outliers removed)")
        print(f"  Conservative cleaning: Basic features, all rows (outliers capped)")

    print(f"\nAdvanced cleaning completed!")
    print(f"Check data/processed/ for results")


if __name__ == "__main__":
    main()