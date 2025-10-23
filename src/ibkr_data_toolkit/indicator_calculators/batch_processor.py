#!/usr/bin/env python3
"""
Batch Processor for Indicator Calculations

This module handles batch processing of multiple symbols and datasets
for indicator calculations and visualizations.

Usage:
    from ibkr_data_toolkit.indicator_calculators import BatchProcessor

    processor = BatchProcessor()
    results = processor.process_directory("data/cleaned/")
"""

import os
import glob
from matplotlib import pyplot as plt
import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Union
import logging
from datetime import datetime
import concurrent.futures
from pathlib import Path

from .calculator import IndicatorCalculator
from .visualizer import IndicatorVisualizer

logging.basicConfig(level=logging.INFO)


class BatchProcessor:
    """
    Batch processor for indicator calculations and visualizations
    """

    def __init__(self, use_talib=True, parallel=True, max_workers=None, verbose=True):
        """
        Initialize batch processor

        Args:
            use_talib: Whether to use TA-Lib for calculations
            parallel: Whether to use parallel processing
            max_workers: Maximum number of worker threads
            verbose: Enable verbose logging
        """
        self.calculator = IndicatorCalculator(use_talib=use_talib, verbose=verbose)
        self.visualizer = IndicatorVisualizer()
        self.parallel = parallel
        self.max_workers = max_workers or min(4, os.cpu_count())
        self.verbose = verbose
        self.processing_report = {}

        if self.verbose:
            logging.info(f"BatchProcessor initialized with {self.max_workers} workers")

    def log(self, message):
        """Log message if verbose mode is enabled"""
        if self.verbose:
            logging.info(message)
            print(message)  # Also print to stdout for test capture

    def extract_symbol_from_filename(self, filename):
        """Extract symbol from filename"""
        # Try common patterns
        basename = os.path.basename(filename).replace('.csv', '')

        # Pattern: cleaned_SYMBOL_timestamp.csv or stock_data_SYMBOL_timestamp.csv
        parts = basename.split('_')
        for part in parts:
            if part.isupper() and 2 <= len(part) <= 5:  # Likely stock symbol
                return part

        # Pattern: SYMBOL.csv or SYMBOL_data.csv
        if len(parts) > 0:
            potential_symbol = parts[0]
            if potential_symbol.isupper() and 2 <= len(potential_symbol) <= 5:
                return potential_symbol

        # Default fallback
        return basename.split('_')[0] if '_' in basename else basename

    def process_single_file(self, file_path, output_dir=None, config=None):
        """
        Process a single CSV file

        Args:
            file_path: Path to CSV file
            output_dir: Output directory for results
            config: Configuration for indicator calculations

        Returns:
            dict: Processing results
        """
        try:
            self.log(f"Processing file: {file_path}")

            # Extract symbol
            symbol = self.extract_symbol_from_filename(file_path)

            # Load data
            df = pd.read_csv(file_path)
            original_shape = df.shape

            # Calculate indicators
            df_with_indicators = self.calculator.calculate_all_indicators(df, config)

            # Prepare output directory
            if output_dir is None:
                output_dir = os.path.join(os.path.dirname(file_path), '..', 'processed')

            os.makedirs(output_dir, exist_ok=True)

            # Save processed data
            output_filename = f"indicators_{symbol}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
            output_path = os.path.join(output_dir, output_filename)
            df_with_indicators.to_csv(output_path, index=False)

            # Get calculation summary
            calc_summary = self.calculator.get_calculation_summary()

            result = {
                'symbol': symbol,
                'input_file': file_path,
                'output_file': output_path,
                'original_shape': original_shape,
                'final_shape': df_with_indicators.shape,
                'indicators_added': calc_summary.get('indicators_added', 0),
                'success': True,
                'error': None
            }

            self.log(f"Successfully processed {symbol}: {result['indicators_added']} indicators added")
            return result

        except Exception as e:
            error_msg = f"Error processing {file_path}: {str(e)}"
            self.log(error_msg)
            return {
                'symbol': self.extract_symbol_from_filename(file_path),
                'input_file': file_path,
                'output_file': None,
                'original_shape': None,
                'final_shape': None,
                'indicators_added': 0,
                'success': False,
                'error': str(e)
            }

    def process_directory(self, input_dir, output_dir=None, pattern="*.csv", config=None):
        """
        Process all CSV files in a directory

        Args:
            input_dir: Input directory containing CSV files
            output_dir: Output directory for results
            pattern: File pattern to match
            config: Configuration for indicator calculations

        Returns:
            dict: Processing results for all files
        """
        self.log(f"Processing directory: {input_dir}")

        # Find all matching files
        search_pattern = os.path.join(input_dir, pattern)
        files = glob.glob(search_pattern)

        if not files:
            self.log(f"No files found matching pattern: {pattern}")
            return {}

        self.log(f"Found {len(files)} files to process")

        if output_dir is None:
            output_dir = os.path.join(input_dir, '..', 'processed')

        results = {}

        if self.parallel and len(files) > 1:
            # Parallel processing
            self.log(f"Using parallel processing with {self.max_workers} workers")

            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                # Submit all tasks
                future_to_file = {
                    executor.submit(self.process_single_file, file_path, output_dir, config): file_path
                    for file_path in files
                }

                # Collect results
                for future in concurrent.futures.as_completed(future_to_file):
                    file_path = future_to_file[future]
                    try:
                        result = future.result()
                        results[file_path] = result
                    except Exception as e:
                        self.log(f"Exception in parallel processing for {file_path}: {e}")
                        results[file_path] = {
                            'symbol': self.extract_symbol_from_filename(file_path),
                            'success': False,
                            'error': str(e)
                        }
        else:
            # Sequential processing
            self.log("Using sequential processing")
            for file_path in files:
                result = self.process_single_file(file_path, output_dir, config)
                results[file_path] = result

        # Generate processing report
        self._generate_processing_report(results, input_dir, output_dir)

        return results

    def create_visualizations(self, processed_data_dir, output_dir=None, symbols=None):
        """
        Create visualizations for processed data

        Args:
            processed_data_dir: Directory containing processed data files
            output_dir: Output directory for visualizations
            symbols: List of symbols to visualize (None for all)

        Returns:
            dict: Visualization results
        """
        self.log("Creating visualizations")

        if output_dir is None:
            output_dir = os.path.join(processed_data_dir, '..', 'visualizations')

        os.makedirs(output_dir, exist_ok=True)

        # Find processed files
        csv_files = glob.glob(os.path.join(processed_data_dir, "indicators_*.csv"))

        if not csv_files:
            self.log("No processed files found for visualization")
            return {}

        visualization_results = {}

        for file_path in csv_files:
            try:
                symbol = self.extract_symbol_from_filename(file_path)

                # Skip if symbols specified and this symbol not in list
                if symbols and symbol not in symbols:
                    continue

                self.log(f"Creating visualizations for {symbol}")

                # Load processed data
                df = pd.read_csv(file_path)

                # Create comprehensive chart
                fig = self.visualizer.plot_comprehensive_chart(df, symbol=symbol)
                chart_path = os.path.join(output_dir, f"comprehensive_chart_{symbol}.png")
                fig.savefig(chart_path, dpi=300, bbox_inches='tight')

                # Create momentum indicators chart
                momentum_fig, _ = self.visualizer.plot_momentum_indicators(df, symbol=symbol)
                momentum_path = os.path.join(output_dir, f"momentum_indicators_{symbol}.png")
                momentum_fig.savefig(momentum_path, dpi=300, bbox_inches='tight')

                # Create volatility indicators chart
                volatility_fig, _ = self.visualizer.plot_volatility_indicators(df, symbol=symbol)
                volatility_path = os.path.join(output_dir, f"volatility_indicators_{symbol}.png")
                volatility_fig.savefig(volatility_path, dpi=300, bbox_inches='tight')

                # Create volume analysis chart
                volume_fig, _ = self.visualizer.plot_volume_analysis(df, symbol=symbol)
                volume_path = os.path.join(output_dir, f"volume_analysis_{symbol}.png")
                volume_fig.savefig(volume_path, dpi=300, bbox_inches='tight')

                visualization_results[symbol] = {
                    'comprehensive_chart': chart_path,
                    'momentum_indicators': momentum_path,
                    'volatility_indicators': volatility_path,
                    'volume_analysis': volume_path,
                    'success': True
                }

                self.log(f"Visualizations created for {symbol}")

            except Exception as e:
                self.log(f"Error creating visualizations for {file_path}: {e}")
                visualization_results[symbol] = {
                    'success': False,
                    'error': str(e)
                }

        return visualization_results

    def create_comparison_analysis(self, processed_data_dir, symbols=None, output_dir=None):
        """
        Create comparison analysis across multiple symbols

        Args:
            processed_data_dir: Directory containing processed data
            symbols: List of symbols to compare
            output_dir: Output directory for analysis

        Returns:
            dict: Comparison analysis results
        """
        self.log("Creating comparison analysis")

        if output_dir is None:
            output_dir = os.path.join(processed_data_dir, '..', 'analysis')

        os.makedirs(output_dir, exist_ok=True)

        # Load all processed data
        csv_files = glob.glob(os.path.join(processed_data_dir, "indicators_*.csv"))
        datasets = {}

        for file_path in csv_files:
            symbol = self.extract_symbol_from_filename(file_path)
            if symbols is None or symbol in symbols:
                df = pd.read_csv(file_path)
                datasets[symbol] = df

        if not datasets:
            self.log("No datasets found for comparison")
            return {}

        try:
            # Create correlation analysis
            self._create_correlation_analysis(datasets, output_dir)

            # Create performance comparison
            self._create_performance_comparison(datasets, output_dir)

            # Create signal analysis
            self._create_signal_analysis(datasets, output_dir)

            return {
                'correlation_analysis': True,
                'performance_comparison': True,
                'signal_analysis': True,
                'success': True
            }

        except Exception as e:
            self.log(f"Error in comparison analysis: {e}")
            return {'success': False, 'error': str(e)}

    def _create_correlation_analysis(self, datasets, output_dir):
        """Create correlation analysis between symbols"""
        # Extract returns for all symbols
        returns_data = {}
        for symbol, df in datasets.items():
            if 'returns' in df.columns:
                returns_data[symbol] = df['returns'].dropna()

        if len(returns_data) < 2:
            return

        # Create correlation matrix
        returns_df = pd.DataFrame(returns_data)
        correlation_matrix = returns_df.corr()

        # Save correlation matrix
        correlation_matrix.to_csv(os.path.join(output_dir, 'correlation_matrix.csv'))

        # Create heatmap
        self.visualizer.create_indicator_heatmap(returns_df)
        plt.savefig(os.path.join(output_dir, 'correlation_heatmap.png'), dpi=300, bbox_inches='tight')

    def _create_performance_comparison(self, datasets, output_dir):
        """Create performance comparison analysis"""
        performance_data = []

        for symbol, df in datasets.items():
            if 'returns' in df.columns and len(df) > 0:
                returns = df['returns'].dropna()
                performance_data.append({
                    'symbol': symbol,
                    'total_return': returns.sum(),
                    'avg_return': returns.mean(),
                    'volatility': returns.std(),
                    'sharpe_ratio': returns.mean() / returns.std() if returns.std() != 0 else 0,
                    'max_drawdown': self._calculate_max_drawdown(df['close']) if 'close' in df.columns else 0
                })

        if performance_data:
            performance_df = pd.DataFrame(performance_data)
            performance_df.to_csv(os.path.join(output_dir, 'performance_comparison.csv'), index=False)

    def _create_signal_analysis(self, datasets, output_dir):
        """Create trading signal analysis"""
        signal_data = []

        for symbol, df in datasets.items():
            buy_signals = df['buy_signal'].sum() if 'buy_signal' in df.columns else 0
            sell_signals = df['sell_signal'].sum() if 'sell_signal' in df.columns else 0

            signal_data.append({
                'symbol': symbol,
                'buy_signals': buy_signals,
                'sell_signals': sell_signals,
                'total_signals': buy_signals + sell_signals,
                'signal_frequency': (buy_signals + sell_signals) / len(df) if len(df) > 0 else 0
            })

        if signal_data:
            signals_df = pd.DataFrame(signal_data)
            signals_df.to_csv(os.path.join(output_dir, 'signal_analysis.csv'), index=False)

    def _calculate_max_drawdown(self, prices):
        """Calculate maximum drawdown"""
        peak = prices.expanding().max()
        drawdown = (prices - peak) / peak
        return drawdown.min()

    def _generate_processing_report(self, results, input_dir, output_dir):
        """Generate processing report"""
        successful = sum(1 for r in results.values() if r['success'])
        failed = len(results) - successful

        total_indicators = sum(r.get('indicators_added', 0) for r in results.values() if r['success'])

        report = {
            'timestamp': datetime.now().isoformat(),
            'input_directory': input_dir,
            'output_directory': output_dir,
            'total_files': len(results),
            'successful': successful,
            'failed': failed,
            'total_indicators_added': total_indicators,
            'results': results
        }

        self.processing_report = report

        # Save report
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_path = os.path.join(output_dir, f'processing_report_{timestamp_str}.txt')
        os.makedirs(output_dir, exist_ok=True)

        with open(report_path, 'w') as f:
            f.write("BATCH PROCESSING REPORT\n")
            f.write("=" * 50 + "\n\n")
            f.write(f"Timestamp: {report['timestamp']}\n")
            f.write(f"Input Directory: {report['input_directory']}\n")
            f.write(f"Output Directory: {report['output_directory']}\n\n")
            f.write(f"SUMMARY\n")
            f.write("-" * 20 + "\n")
            f.write(f"Total Files Processed: {report['total_files']}\n")
            f.write(f"Successful: {report['successful']}\n")
            f.write(f"Failed: {report['failed']}\n")
            f.write(f"Total Indicators Added: {report['total_indicators_added']}\n\n")

            f.write("DETAILED RESULTS\n")
            f.write("-" * 20 + "\n")
            for file_path, result in results.items():
                f.write(f"\nFile: {os.path.basename(file_path)}\n")
                f.write(f"Symbol: {result['symbol']}\n")
                f.write(f"Success: {result['success']}\n")
                if result['success']:
                    f.write(f"Indicators Added: {result['indicators_added']}\n")
                    f.write(f"Final Shape: {result['final_shape']}\n")
                else:
                    f.write(f"Error: {result['error']}\n")

        self.log(f"Processing report saved to: {report_path}")

    def get_processing_report(self):
        """Get the processing report"""
        return self.processing_report


def main():
    """Example usage of BatchProcessor"""
    print("IBKR Batch Processor - Example Usage")
    print("=" * 50)

    # Initialize processor
    processor = BatchProcessor(use_talib=True, parallel=True, verbose=True)

    # Process directory
    input_dir = "../../../data/cleaned/"
    if not os.path.exists(input_dir):
        input_dir = "../data/cleaned/"

    if os.path.exists(input_dir):
        print(f"Processing directory: {input_dir}")

        # Process all files
        results = processor.process_directory(input_dir)

        # Create visualizations
        processed_dir = os.path.join(input_dir, '..', 'processed')
        if os.path.exists(processed_dir):
            viz_results = processor.create_visualizations(processed_dir)
            print(f"Created visualizations for {len(viz_results)} symbols")

            # Create comparison analysis
            comparison_results = processor.create_comparison_analysis(processed_dir)
            print(f"Comparison analysis completed: {comparison_results.get('success', False)}")

        # Display summary
        report = processor.get_processing_report()
        print(f"\nProcessing Summary:")
        print(f"Files processed: {report['total_files']}")
        print(f"Successful: {report['successful']}")
        print(f"Failed: {report['failed']}")
        print(f"Total indicators added: {report['total_indicators_added']}")

    else:
        print(f"Input directory not found: {input_dir}")
        print("Please ensure you have cleaned data available")


if __name__ == "__main__":
    main()