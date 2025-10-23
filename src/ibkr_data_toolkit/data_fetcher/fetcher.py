#!/usr/bin/env python3
"""
IBKR Historical Data Fetcher

This script connects to Interactive Brokers TWS/Gateway and fetches delayed historical data for stocks.
Requires TWS or IB Gateway to be running and connected.

Dependencies:
    pip install ib_insync pandas

Usage:
    python ibkr_historical_data.py
"""

import asyncio
import pandas as pd
from datetime import datetime, timedelta
from ib_insync import IB, Stock, util
import logging

logging.basicConfig(level=logging.INFO)


class IBKRDataFetcher:
    def __init__(self, host='127.0.0.1', port=7497, client_id=1):
        """
        Initialize IBKR connection parameters

        Args:
            host: TWS/Gateway host (default: localhost)
            port: TWS port 7497 (live) or 7496 (paper), Gateway port 4001 (live) or 4002 (paper)
            client_id: Unique client identifier
        """
        self.ib = IB()
        self.host = host
        self.port = port
        self.client_id = client_id
        self.connected = False

    def connect(self):
        """Connect to TWS/Gateway"""
        try:
            self.ib.connect(self.host, self.port, clientId=self.client_id)
            self.connected = True
            print(f"Connected to IBKR at {self.host}:{self.port}")
            return True
        except Exception as e:
            print(f"Failed to connect to IBKR: {e}")
            print("Make sure TWS or IB Gateway is running and accepting connections")
            return False

    def disconnect(self):
        """Disconnect from TWS/Gateway"""
        if self.connected:
            self.ib.disconnect()
            self.connected = False
            print("Disconnected from IBKR")

    def create_stock_contract(self, symbol, exchange='SMART', currency='USD'):
        """
        Create a stock contract

        Args:
            symbol: Stock symbol (e.g., 'AAPL')
            exchange: Exchange (default: 'SMART' for best execution)
            currency: Currency (default: 'USD')
        """
        return Stock(symbol, exchange, currency)

    def fetch_historical_data(self, symbol, duration='1 Y', bar_size='1 day',
                            what_to_show='TRADES', exchange='SMART', currency='USD'):
        """
        Fetch historical data for a stock

        Args:
            symbol: Stock symbol
            duration: How far back to go (e.g., '1 Y', '6 M', '30 D')
            bar_size: Bar size ('1 min', '5 mins', '1 hour', '1 day', etc.)
            what_to_show: Data type ('TRADES', 'MIDPOINT', 'BID', 'ASK')
            exchange: Exchange
            currency: Currency

        Returns:
            pandas.DataFrame with historical data
        """
        if not self.connected:
            print("Not connected to IBKR. Call connect() first.")
            return None

        try:
            # Create stock contract
            contract = self.create_stock_contract(symbol, exchange, currency)

            # Request historical data
            print(f"Fetching {duration} of {bar_size} data for {symbol}...")
            bars = self.ib.reqHistoricalData(
                contract,
                endDateTime='',
                durationStr=duration,
                barSizeSetting=bar_size,
                whatToShow=what_to_show,
                useRTH=True,  # Regular Trading Hours only
                formatDate=1
            )

            if not bars:
                print(f"No data received for {symbol}")
                return None

            # Convert to DataFrame
            df = util.df(bars)
            df['symbol'] = symbol

            print(f"Retrieved {len(df)} bars for {symbol}")
            return df

        except Exception as e:
            print(f"Error fetching data for {symbol}: {e}")
            return None

    def fetch_multiple_symbols(self, symbols, **kwargs):
        """
        Fetch historical data for multiple symbols

        Args:
            symbols: List of stock symbols
            **kwargs: Arguments passed to fetch_historical_data()

        Returns:
            dict: Symbol -> DataFrame mapping
        """
        results = {}

        for symbol in symbols:
            print(f"\nProcessing {symbol}...")
            df = self.fetch_historical_data(symbol, **kwargs)
            if df is not None:
                results[symbol] = df

            # Small delay between requests to avoid rate limiting
            self.ib.sleep(0.5)

        return results

    def save_to_csv(self, data, filename=None):
        """
        Save data to CSV file

        Args:
            data: DataFrame or dict of DataFrames
            filename: Output filename (auto-generated if None)
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        if isinstance(data, dict):
            # Multiple symbols
            for symbol, df in data.items():
                if filename:
                    file_path = f"{filename}_{symbol}_{timestamp}.csv"
                else:
                    file_path = f"historical_data_{symbol}_{timestamp}.csv"

                df.to_csv(file_path, index=False)
                print(f"Saved {symbol} data to {file_path}")
        else:
            # Single DataFrame
            if filename:
                file_path = f"{filename}_{timestamp}.csv"
            else:
                file_path = f"historical_data_{timestamp}.csv"

            data.to_csv(file_path, index=False)
            print(f"Saved data to {file_path}")


def main():
    """Main function demonstrating usage"""

    # Configuration
    symbols = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN']

    # Initialize fetcher
    fetcher = IBKRDataFetcher(
        host='127.0.0.1',
        port=7497,  # TWS live port (use 7496 for paper trading)
        client_id=1
    )

    try:
        # Connect to IBKR
        if not fetcher.connect():
            return

        # Example 1: Fetch data for a single symbol
        print("=== Single Symbol Example ===")
        aapl_data = fetcher.fetch_historical_data(
            symbol='AAPL',
            duration='3 M',
            bar_size='1 day'
        )

        if aapl_data is not None:
            print(f"\nAAPL Data Preview:")
            print(aapl_data.head())
            print(f"\nColumns: {list(aapl_data.columns)}")

        # Example 2: Fetch data for multiple symbols
        print("\n=== Multiple Symbols Example ===")
        all_data = fetcher.fetch_multiple_symbols(
            symbols=symbols,
            duration='1 M',
            bar_size='1 day'
        )

        # Display summary
        print(f"\n=== Summary ===")
        for symbol, df in all_data.items():
            print(f"{symbol}: {len(df)} bars, Date range: {df['date'].min()} to {df['date'].max()}")

        # Save to CSV files
        print(f"\n=== Saving Data ===")
        fetcher.save_to_csv(all_data, "stock_data")

    except KeyboardInterrupt:
        print("\nScript interrupted by user")
    except Exception as e:
        print(f"Error in main: {e}")
    finally:
        # Always disconnect
        fetcher.disconnect()


if __name__ == "__main__":
    main()