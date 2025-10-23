#!/usr/bin/env python3
"""
Basic Usage Example for IBKR Data Toolkit

This example demonstrates how to:
1. Fetch historical data from IBKR
2. Clean and prepare the data
3. Save results for analysis
"""

import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ibkr_data_toolkit import IBKRDataFetcher, DataCleaner


def main():
    print("IBKR Data Toolkit - Basic Usage Example")
    print("=" * 50)

    # Configuration
    symbols = ['AAPL', 'MSFT', 'GOOGL']

    # Step 1: Fetch Data
    print("\n1. Fetching Historical Data...")
    fetcher = IBKRDataFetcher(host='127.0.0.1', port=7497, client_id=1)

    try:
        # Connect to IBKR
        if not fetcher.connect():
            print("Failed to connect to IBKR. Make sure TWS/Gateway is running.")
            return

        # Fetch data
        all_data = fetcher.fetch_multiple_symbols(
            symbols=symbols,
            duration='3 M',
            bar_size='1 day'
        )

        # Save raw data
        fetcher.save_to_csv(all_data, "../data/raw/example_data")
        print(f"Fetched data for {len(all_data)} symbols")

    finally:
        fetcher.disconnect()

    # Step 2: Clean Data
    print("\n2. Cleaning Data...")
    cleaner = DataCleaner(verbose=True)

    # Clean each dataset
    cleaned_data = {}
    for symbol, df in all_data.items():
        print(f"\nCleaning {symbol}...")
        df_clean = cleaner.clean_data(df, symbol=symbol)
        cleaned_data[symbol] = df_clean

        # Save cleaned data
        output_file = f"../data/cleaned/cleaned_{symbol}_example.csv"
        df_clean.to_csv(output_file, index=False)
        print(f"Saved cleaned {symbol} data: {df_clean.shape}")

    # Generate cleaning report
    cleaner.generate_cleaning_report("../reports/example_cleaning_report.txt")

    # Step 3: Display Summary
    print("\n3. Summary")
    print("-" * 30)
    for symbol, df in cleaned_data.items():
        print(f"{symbol}: {df.shape[0]} rows, {df.shape[1]} features")
        print(f"  Date range: {df['date'].min()} to {df['date'].max()}")
        print(f"  Features: {list(df.columns[:10])}...")  # Show first 10 columns

    print(f"\nFiles saved to:")
    print(f"  Raw data: data/raw/")
    print(f"  Cleaned data: data/cleaned/")
    print(f"  Reports: reports/")


if __name__ == "__main__":
    main()