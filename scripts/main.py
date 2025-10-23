#!/usr/bin/env python3
"""
IBKR Data Toolkit - Main Pipeline Script

This script orchestrates the complete data pipeline:
1. Fetch historical data from IBKR
2. Clean and prepare the data
3. Calculate technical indicators
4. Generate visualizations and reports

Usage:
    python main.py                          # Run with default configuration
    python main.py --symbols AAPL MSFT     # Specify symbols
    python main.py --quick                  # Quick run with minimal data
    python main.py --config custom.yaml    # Use custom configuration
    python main.py --skip-fetch            # Skip data fetching step
    python main.py --no-viz                # Skip visualizations
"""

import argparse
import sys
import os
import time
import logging
from datetime import datetime
from pathlib import Path

# Add src to path for imports
project_root = os.path.dirname(os.path.dirname(__file__))  # Go up one level from scripts/
sys.path.insert(0, os.path.join(project_root, 'src'))

from ibkr_data_toolkit import (
    IBKRDataFetcher,
    DataCleaner,
    IndicatorCalculator,
    IndicatorVisualizer,
    BatchProcessor
)
from ibkr_data_toolkit.utils.config import load_config


class IBKRPipeline:
    """
    Main pipeline orchestrator for IBKR data processing
    """

    def __init__(self, config_path=None, verbose=True):
        """
        Initialize the pipeline

        Args:
            config_path: Path to configuration file
            verbose: Enable verbose logging
        """
        self.verbose = verbose
        self.config = load_config(config_path) if config_path else self._get_default_config()
        self.setup_logging()
        self.setup_directories()

        # Initialize components
        self.fetcher = None
        self.cleaner = None
        self.batch_processor = None

        # Pipeline state
        self.pipeline_report = {
            'start_time': None,
            'end_time': None,
            'steps_completed': [],
            'errors': [],
            'symbols_processed': [],
            'files_generated': []
        }

    def setup_logging(self):
        """Setup logging configuration"""
        log_level = getattr(logging, self.config.get('logging', {}).get('level', 'INFO'))
        log_format = self.config.get('logging', {}).get('format',
                                                        '%(asctime)s - %(name)s - %(levelname)s - %(message)s')

        # Get project root and create logs directory
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # Parent of scripts/
        logs_dir = os.path.join(project_root, 'logs')
        os.makedirs(logs_dir, exist_ok=True)

        # Configure logging
        log_file_path = os.path.join(logs_dir, f'pipeline_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler(log_file_path),
                logging.StreamHandler(sys.stdout)
            ]
        )

        self.logger = logging.getLogger('IBKRPipeline')

    def setup_directories(self):
        """Create necessary directories"""
        # Get the project root directory (parent of scripts directory)
        self.project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        directories = [
            'data/raw',
            'data/cleaned',
            'data/processed',
            'reports',
            'visualizations',
            'logs'
        ]

        for directory in directories:
            full_path = os.path.join(self.project_root, directory)
            os.makedirs(full_path, exist_ok=True)

        self.logger.info(f"Created necessary directories in: {self.project_root}")

    def _get_default_config(self):
        """Get default configuration if no config file provided"""
        return {
            'ibkr': {
                'host': '127.0.0.1',
                'port': 7497,
                'client_id': 1,
                'timeout': 60
            },
            'data_fetching': {
                'default_symbols': ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'AMZN'],
                'default_duration': '3 M',
                'default_bar_size': '1 day',
                'default_what_to_show': 'TRADES',
                'default_exchange': 'SMART',
                'default_currency': 'USD',
                'use_rth': True,
                'request_delay': 0.5
            },
            'data_cleaning': {
                'handle_missing': 'interpolate',
                'handle_outliers': 'cap',
                'add_features': True,
                'add_technical': True,
                'normalize': 'robust',
                'add_time': True
            },
            'logging': {
                'level': 'INFO'
            }
        }

    def log_step(self, step_name, status='started'):
        """Log pipeline step"""
        if status == 'started':
            self.logger.info(f"[START] Starting: {step_name}")
        elif status == 'completed':
            self.logger.info(f"[OK] Completed: {step_name}")
            self.pipeline_report['steps_completed'].append(step_name)
        elif status == 'error':
            self.logger.error(f"[ERROR] Error in: {step_name}")
            self.pipeline_report['errors'].append(step_name)

    def step_1_fetch_data(self, symbols=None, duration=None, bar_size=None):
        """
        Step 1: Fetch historical data from IBKR
        """
        self.log_step("Data Fetching", "started")

        try:
            # Get configuration
            ibkr_config = self.config.get('ibkr', {})
            fetching_config = self.config.get('data_fetching', {})

            # Use provided symbols or default
            if symbols is None:
                symbols = fetching_config.get('default_symbols', ['AAPL', 'MSFT'])

            # Initialize fetcher
            self.fetcher = IBKRDataFetcher(
                host=ibkr_config.get('host', '127.0.0.1'),
                port=ibkr_config.get('port', 7497),
                client_id=ibkr_config.get('client_id', 1)
            )

            # Connect to IBKR
            if not self.fetcher.connect():
                raise Exception("Failed to connect to IBKR. Ensure TWS/Gateway is running.")

            self.logger.info(f"Connected to IBKR at {ibkr_config.get('host')}:{ibkr_config.get('port')}")

            # Fetch data for each symbol
            all_data = {}
            for symbol in symbols:
                self.logger.info(f"Fetching data for {symbol}...")

                data = self.fetcher.fetch_historical_data(
                    symbol=symbol,
                    duration=duration or fetching_config.get('default_duration', '3 M'),
                    bar_size=bar_size or fetching_config.get('default_bar_size', '1 day'),
                    what_to_show=fetching_config.get('default_what_to_show', 'TRADES'),
                    exchange=fetching_config.get('default_exchange', 'SMART'),
                    currency=fetching_config.get('default_currency', 'USD')
                )

                if data is not None:
                    all_data[symbol] = data
                    self.pipeline_report['symbols_processed'].append(symbol)
                    self.logger.info(f"Successfully fetched {len(data)} bars for {symbol}")
                else:
                    self.logger.warning(f"No data received for {symbol}")

                # Delay between requests
                time.sleep(fetching_config.get('request_delay', 0.5))

            # Save raw data
            if all_data:
                raw_data_path = os.path.join(self.project_root, "data", "raw", "raw_data")
                self.fetcher.save_to_csv(all_data, raw_data_path)
                self.logger.info(f"Saved raw data for {len(all_data)} symbols to {os.path.join(self.project_root, 'data', 'raw')}")

                # Track generated files
                for symbol in all_data.keys():
                    # Estimate filename pattern
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    filename = os.path.join(self.project_root, "data", "raw", f"raw_data_{symbol}_{timestamp}.csv")
                    self.pipeline_report['files_generated'].append(filename)

            # Disconnect
            self.fetcher.disconnect()

            self.log_step("Data Fetching", "completed")
            return all_data

        except Exception as e:
            self.logger.error(f"Error in data fetching: {e}")
            self.log_step("Data Fetching", "error")
            if self.fetcher:
                self.fetcher.disconnect()
            raise

    def step_2_clean_data(self):
        """
        Step 2: Clean and prepare the data
        """
        self.log_step("Data Cleaning", "started")

        try:
            # Initialize cleaner
            self.cleaner = DataCleaner(verbose=self.verbose)

            # Get cleaning configuration
            cleaning_config = self.config.get('data_cleaning', {})

            # Process all files in raw data directory
            raw_data_dir = os.path.join(self.project_root, "data", "raw")
            cleaned_data_dir = os.path.join(self.project_root, "data", "cleaned")

            if not os.path.exists(raw_data_dir):
                raise Exception(f"No raw data directory found at {raw_data_dir}. Run data fetching first.")

            results = self.cleaner.clean_directory(
                raw_data_dir,
                output_dir=cleaned_data_dir,
                config=cleaning_config
            )

            if not results:
                raise Exception("No files were cleaned")

            # Count successful cleanings
            successful = sum(1 for r in results.values() if r['success'])
            total_files = len(results)

            self.logger.info(f"Cleaned {successful}/{total_files} files successfully")

            # Generate cleaning report
            report_path = os.path.join(self.project_root, "reports", f"cleaning_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
            self.cleaner.generate_cleaning_report(report_path)
            self.pipeline_report['files_generated'].append(report_path)

            # Track cleaned files
            for result in results.values():
                if result['success'] and result.get('output_path'):
                    self.pipeline_report['files_generated'].append(result['output_path'])

            self.log_step("Data Cleaning", "completed")
            return results

        except Exception as e:
            self.logger.error(f"Error in data cleaning: {e}")
            self.log_step("Data Cleaning", "error")
            raise

    def step_3_calculate_indicators(self, create_visualizations=True):
        """
        Step 3: Calculate technical indicators
        """
        self.log_step("Indicator Calculation", "started")

        try:
            # Initialize batch processor
            self.batch_processor = BatchProcessor(
                use_talib=True,
                parallel=True,
                verbose=self.verbose
            )

            # Process cleaned data directory
            cleaned_data_dir = os.path.join(self.project_root, "data", "cleaned")
            processed_data_dir = os.path.join(self.project_root, "data", "processed")

            if not os.path.exists(cleaned_data_dir):
                raise Exception(f"No cleaned data directory found at {cleaned_data_dir}. Run data cleaning first.")

            # Calculate indicators for all files
            results = self.batch_processor.process_directory(
                cleaned_data_dir,
                output_dir=processed_data_dir
            )

            if not results:
                raise Exception("No indicators were calculated")

            # Count successful calculations
            successful = sum(1 for r in results.values() if r['success'])
            total_indicators = sum(r.get('indicators_added', 0) for r in results.values() if r['success'])

            self.logger.info(f"Calculated indicators for {successful} symbols")
            self.logger.info(f"Total indicators added: {total_indicators}")

            # Track processed files
            for result in results.values():
                if result['success'] and result.get('output_file'):
                    self.pipeline_report['files_generated'].append(result['output_file'])

            self.log_step("Indicator Calculation", "completed")

            # Create visualizations if requested
            if create_visualizations:
                self.step_4_create_visualizations()

            return results

        except Exception as e:
            self.logger.error(f"Error in indicator calculation: {e}")
            self.log_step("Indicator Calculation", "error")
            raise

    def step_4_create_visualizations(self):
        """
        Step 4: Create visualizations and analysis
        """
        self.log_step("Visualization Creation", "started")

        try:
            if not self.batch_processor:
                self.batch_processor = BatchProcessor(use_talib=True, verbose=self.verbose)

            processed_data_dir = os.path.join(self.project_root, "data", "processed")
            visualizations_dir = os.path.join(self.project_root, "visualizations")
            reports_dir = os.path.join(self.project_root, "reports")

            if not os.path.exists(processed_data_dir):
                raise Exception(f"No processed data directory found at {processed_data_dir}. Run indicator calculation first.")

            # Create visualizations
            viz_results = self.batch_processor.create_visualizations(
                processed_data_dir,
                output_dir=visualizations_dir
            )

            self.logger.info(f"Created visualizations for {len(viz_results)} symbols")

            # Create comparison analysis
            comparison_results = self.batch_processor.create_comparison_analysis(
                processed_data_dir,
                output_dir=reports_dir
            )

            if comparison_results.get('success'):
                self.logger.info("Comparison analysis completed successfully")

            # Track visualization files
            for symbol, files in viz_results.items():
                if files.get('success'):
                    for chart_type, path in files.items():
                        if chart_type != 'success' and isinstance(path, str):
                            self.pipeline_report['files_generated'].append(path)

            self.log_step("Visualization Creation", "completed")

        except Exception as e:
            self.logger.error(f"Error in visualization creation: {e}")
            self.log_step("Visualization Creation", "error")
            # Don't raise - visualizations are optional

    def run_full_pipeline(self, symbols=None, duration=None, bar_size=None,
                         skip_fetch=False, create_visualizations=True):
        """
        Run the complete pipeline
        """
        self.pipeline_report['start_time'] = datetime.now()

        self.logger.info("[PIPELINE] Starting IBKR Data Toolkit Pipeline")
        self.logger.info("=" * 60)

        try:
            # Step 1: Fetch Data (optional)
            if not skip_fetch:
                fetch_results = self.step_1_fetch_data(symbols, duration, bar_size)
                self.logger.info(f"Fetched data for {len(fetch_results)} symbols")
            else:
                self.logger.info("Skipping data fetching step")

            # Step 2: Clean Data
            clean_results = self.step_2_clean_data()
            self.logger.info(f"Cleaned {sum(1 for r in clean_results.values() if r['success'])} files")

            # Step 3: Calculate Indicators
            indicator_results = self.step_3_calculate_indicators(create_visualizations)
            successful_indicators = sum(1 for r in indicator_results.values() if r['success'])
            self.logger.info(f"Calculated indicators for {successful_indicators} symbols")

            self.pipeline_report['end_time'] = datetime.now()
            duration = self.pipeline_report['end_time'] - self.pipeline_report['start_time']

            self.logger.info("[SUCCESS] Pipeline completed successfully!")
            self.logger.info(f"Total duration: {duration}")
            self.logger.info(f"Files generated: {len(self.pipeline_report['files_generated'])}")

            # Generate final report
            self.generate_pipeline_report()

            return True

        except Exception as e:
            self.pipeline_report['end_time'] = datetime.now()
            self.pipeline_report['errors'].append(f"Pipeline failure: {str(e)}")
            self.logger.error(f"[FAILED] Pipeline failed: {e}")
            self.generate_pipeline_report()
            return False

    def generate_pipeline_report(self):
        """Generate comprehensive pipeline report"""
        report_path = os.path.join(self.project_root, "reports", f"pipeline_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")

        with open(report_path, 'w') as f:
            f.write("IBKR DATA TOOLKIT - PIPELINE REPORT\n")
            f.write("=" * 60 + "\n\n")

            f.write(f"Start Time: {self.pipeline_report['start_time']}\n")
            f.write(f"End Time: {self.pipeline_report['end_time']}\n")

            if self.pipeline_report['start_time'] and self.pipeline_report['end_time']:
                duration = self.pipeline_report['end_time'] - self.pipeline_report['start_time']
                f.write(f"Total Duration: {duration}\n\n")

            f.write(f"STEPS COMPLETED\n")
            f.write("-" * 20 + "\n")
            for step in self.pipeline_report['steps_completed']:
                f.write(f"[OK] {step}\n")

            if self.pipeline_report['errors']:
                f.write(f"\nERRORS\n")
                f.write("-" * 20 + "\n")
                for error in self.pipeline_report['errors']:
                    f.write(f"[ERROR] {error}\n")

            f.write(f"\nSYMBOLS PROCESSED\n")
            f.write("-" * 20 + "\n")
            for symbol in self.pipeline_report['symbols_processed']:
                f.write(f"[DATA] {symbol}\n")

            f.write(f"\nFILES GENERATED ({len(self.pipeline_report['files_generated'])})\n")
            f.write("-" * 20 + "\n")
            for file_path in self.pipeline_report['files_generated']:
                f.write(f"[FILE] {file_path}\n")

        self.logger.info(f"Pipeline report saved to: {report_path}")

    def run_quick_demo(self):
        """Run a quick demonstration with minimal data"""
        self.logger.info("🏃‍♂️ Running Quick Demo Mode")

        # Use just one symbol with short duration
        demo_symbols = ['AAPL']
        demo_duration = '5 D'  # 5 days

        return self.run_full_pipeline(
            symbols=demo_symbols,
            duration=demo_duration,
            create_visualizations=True
        )


def main():
    """Main function with CLI interface"""
    parser = argparse.ArgumentParser(
        description='IBKR Data Toolkit - Complete Pipeline',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                                    # Run with defaults
  python main.py --symbols AAPL MSFT GOOGL         # Specific symbols
  python main.py --quick                            # Quick demo
  python main.py --skip-fetch                      # Skip data fetching
  python main.py --duration "1 M" --bar-size "1 hour"  # Custom timeframe
  python main.py --config config/custom.yaml       # Custom configuration
        """
    )

    parser.add_argument('--symbols', nargs='+', help='Stock symbols to process')
    parser.add_argument('--duration', default=None, help='Data duration (e.g., "3 M", "1 Y")')
    parser.add_argument('--bar-size', default=None, help='Bar size (e.g., "1 day", "1 hour")')
    parser.add_argument('--config', help='Path to configuration file')
    parser.add_argument('--skip-fetch', action='store_true', help='Skip data fetching step')
    parser.add_argument('--no-viz', action='store_true', help='Skip visualization creation')
    parser.add_argument('--quick', action='store_true', help='Run quick demo with minimal data')
    parser.add_argument('--verbose', action='store_true', default=True, help='Enable verbose logging')

    args = parser.parse_args()

    try:
        # Initialize pipeline
        pipeline = IBKRPipeline(
            config_path=args.config,
            verbose=args.verbose
        )

        # Run pipeline based on arguments
        if args.quick:
            success = pipeline.run_quick_demo()
        else:
            success = pipeline.run_full_pipeline(
                symbols=args.symbols,
                duration=args.duration,
                bar_size=args.bar_size,
                skip_fetch=args.skip_fetch,
                create_visualizations=not args.no_viz
            )

        # Exit with appropriate code
        exit_code = 0 if success else 1
        sys.exit(exit_code)

    except KeyboardInterrupt:
        print("\n[WARNING] Pipeline interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"[FATAL] Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()