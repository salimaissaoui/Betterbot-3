#!/usr/bin/env python3
"""
Indicator Calculation Example

Demonstrates how to calculate and visualize technical indicators
using the IBKR Data Toolkit.
"""

import sys
import os
import pandas as pd

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from ibkr_data_toolkit import IndicatorCalculator, IndicatorVisualizer, BatchProcessor


def example_single_symbol():
    """Example: Calculate indicators for a single symbol"""
    print("\n" + "="*60)
    print("EXAMPLE 1: Single Symbol Indicator Calculation")
    print("="*60)

    # Initialize calculator
    calculator = IndicatorCalculator(use_talib=True, verbose=True)

    # Load sample data (assuming it exists)
    data_path = "../data/cleaned/"
    csv_files = []

    # Look for CSV files
    if os.path.exists(data_path):
        csv_files = [f for f in os.listdir(data_path) if f.endswith('.csv')]

    if not csv_files:
        print("No cleaned data found. Please run the data fetcher and cleaner first.")
        return

    # Process first available file
    sample_file = os.path.join(data_path, csv_files[0])
    print(f"Processing: {sample_file}")

    # Load data
    df = pd.read_csv(sample_file)
    print(f"Original data shape: {df.shape}")

    # Calculate indicators
    df_with_indicators = calculator.calculate_all_indicators(df)
    print(f"Data with indicators shape: {df_with_indicators.shape}")

    # Get calculation summary
    summary = calculator.get_calculation_summary()
    print(f"Indicators added: {summary['indicators_added']}")

    # Display some indicator columns
    indicator_columns = [col for col in df_with_indicators.columns
                        if col not in ['date', 'open', 'high', 'low', 'close', 'volume', 'symbol']]
    print(f"Available indicators: {indicator_columns[:10]}...")  # Show first 10

    # Save results
    output_file = sample_file.replace('cleaned_', 'indicators_')
    df_with_indicators.to_csv(output_file, index=False)
    print(f"Results saved to: {output_file}")

    return df_with_indicators


def example_custom_indicators():
    """Example: Calculate custom indicators"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Custom Indicator Configuration")
    print("="*60)

    # Custom configuration
    config = {
        'moving_averages': True,
        'momentum_indicators': True,
        'volatility_indicators': False,  # Skip volatility indicators
        'volume_indicators': True,
        'custom_indicators': True,
        'trading_signals': True
    }

    calculator = IndicatorCalculator(use_talib=True, verbose=True)

    # Custom indicators configuration
    custom_indicators = {
        'custom_ma': {'period': 30},
        'price_channels': {'period': 14},
        'volatility_ratio': {'short_period': 5, 'long_period': 15}
    }

    # Load sample data
    data_path = "../data/cleaned/"
    if os.path.exists(data_path):
        csv_files = [f for f in os.listdir(data_path) if f.endswith('.csv')]
        if csv_files:
            sample_file = os.path.join(data_path, csv_files[0])
            df = pd.read_csv(sample_file)

            # Calculate indicators with custom config
            df_with_indicators = calculator.calculate_all_indicators(df, config)

            # Add custom indicators
            df_with_custom = calculator.calculate_custom_indicators(df_with_indicators, custom_indicators)

            print(f"Custom indicators added. Final shape: {df_with_custom.shape}")
            return df_with_custom

    print("No data available for custom indicator example")
    return None


def example_visualization():
    """Example: Create visualizations"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Indicator Visualization")
    print("="*60)

    # Load data with indicators
    data_path = "../data/cleaned/"
    if not os.path.exists(data_path):
        print("No data directory found")
        return

    csv_files = [f for f in os.listdir(data_path) if f.endswith('.csv')]
    if not csv_files:
        print("No CSV files found")
        return

    sample_file = os.path.join(data_path, csv_files[0])
    df = pd.read_csv(sample_file)

    # Calculate indicators if not present
    required_indicators = ['sma_20', 'rsi', 'macd']
    if not all(col in df.columns for col in required_indicators):
        print("Calculating indicators for visualization...")
        calculator = IndicatorCalculator()
        df = calculator.calculate_all_indicators(df)

    # Extract symbol from filename
    symbol = os.path.basename(sample_file).split('_')[1] if '_' in sample_file else 'UNKNOWN'

    # Initialize visualizer
    visualizer = IndicatorVisualizer(style='dark', figsize=(15, 12))

    # Create comprehensive chart
    print("Creating comprehensive chart...")
    fig = visualizer.plot_comprehensive_chart(df, symbol=symbol)

    # Save chart
    os.makedirs("../reports", exist_ok=True)
    output_path = f"../reports/comprehensive_chart_{symbol}.png"
    fig.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Comprehensive chart saved to: {output_path}")

    # Create momentum indicators chart
    print("Creating momentum indicators chart...")
    momentum_fig, _ = visualizer.plot_momentum_indicators(df, symbol=symbol)
    momentum_path = f"../reports/momentum_indicators_{symbol}.png"
    momentum_fig.savefig(momentum_path, dpi=300, bbox_inches='tight')
    print(f"Momentum chart saved to: {momentum_path}")

    # Create signal analysis
    if 'buy_signal' in df.columns or 'sell_signal' in df.columns:
        print("Creating signal analysis...")
        signal_fig, _ = visualizer.plot_signal_analysis(df, symbol=symbol)
        signal_path = f"../reports/signal_analysis_{symbol}.png"
        signal_fig.savefig(signal_path, dpi=300, bbox_inches='tight')
        print(f"Signal analysis saved to: {signal_path}")


def example_batch_processing():
    """Example: Batch processing multiple symbols"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Batch Processing")
    print("="*60)

    # Initialize batch processor
    processor = BatchProcessor(use_talib=True, parallel=True, verbose=True)

    # Process directory
    input_dir = "../data/cleaned/"
    if not os.path.exists(input_dir):
        print("No cleaned data directory found")
        return

    print(f"Batch processing directory: {input_dir}")

    # Process all files
    results = processor.process_directory(input_dir)

    if not results:
        print("No files processed")
        return

    # Display results summary
    successful = sum(1 for r in results.values() if r['success'])
    total_indicators = sum(r.get('indicators_added', 0) for r in results.values() if r['success'])

    print(f"\nBatch Processing Results:")
    print(f"Files processed: {len(results)}")
    print(f"Successful: {successful}")
    print(f"Total indicators added: {total_indicators}")

    # Create visualizations for processed data
    processed_dir = os.path.join(input_dir, '..', 'processed')
    if os.path.exists(processed_dir):
        print("\nCreating batch visualizations...")
        viz_results = processor.create_visualizations(processed_dir)
        print(f"Visualizations created for {len(viz_results)} symbols")

        # Create comparison analysis
        print("Creating comparison analysis...")
        comparison_results = processor.create_comparison_analysis(processed_dir)
        if comparison_results.get('success'):
            print("Comparison analysis completed successfully")

    # Display processing report
    report = processor.get_processing_report()
    print(f"\nDetailed report available with {report['total_files']} files")


def example_indicator_exploration():
    """Example: Explore available indicators"""
    print("\n" + "="*60)
    print("EXAMPLE 5: Indicator Exploration")
    print("="*60)

    # Create sample data for demonstration
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    np.random.seed(42)

    # Generate realistic price data
    price = 100
    prices = []
    volumes = []

    for _ in range(100):
        change = np.random.normal(0, 0.02)  # 2% daily volatility
        price *= (1 + change)
        prices.append(price)
        volumes.append(np.random.randint(1000000, 5000000))

    # Create OHLC data
    df_sample = pd.DataFrame({
        'date': dates,
        'close': prices,
        'open': [p * (1 + np.random.normal(0, 0.005)) for p in prices],
        'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
        'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
        'volume': volumes
    })

    # Ensure OHLC consistency
    df_sample['high'] = df_sample[['open', 'high', 'low', 'close']].max(axis=1)
    df_sample['low'] = df_sample[['open', 'high', 'low', 'close']].min(axis=1)

    print("Generated sample data with shape:", df_sample.shape)

    # Calculate all indicators
    calculator = IndicatorCalculator(use_talib=True, verbose=True)
    df_with_indicators = calculator.calculate_all_indicators(df_sample)

    print(f"Data with indicators shape: {df_with_indicators.shape}")

    # Group indicators by category
    all_columns = df_with_indicators.columns.tolist()
    base_columns = ['date', 'open', 'high', 'low', 'close', 'volume']

    indicator_categories = {
        'Moving Averages': [col for col in all_columns if 'sma_' in col or 'ema_' in col],
        'Momentum': [col for col in all_columns if any(x in col for x in ['rsi', 'stoch', 'williams', 'roc'])],
        'Trend': [col for col in all_columns if any(x in col for x in ['macd', 'adx', 'plus_di', 'minus_di'])],
        'Volatility': [col for col in all_columns if any(x in col for x in ['bb_', 'atr', 'keltner'])],
        'Volume': [col for col in all_columns if any(x in col for x in ['obv', 'ad_line', 'volume_', 'vpt'])],
        'Custom': [col for col in all_columns if any(x in col for x in ['ichimoku', 'fib_', 'pivot', 'vwap'])],
        'Signals': [col for col in all_columns if 'signal' in col or any(x in col for x in ['buy_', 'sell_', 'bullish', 'bearish'])]
    }

    print("\nAvailable Indicators by Category:")
    print("-" * 40)
    for category, indicators in indicator_categories.items():
        if indicators:
            print(f"\n{category} ({len(indicators)} indicators):")
            for indicator in indicators:
                print(f"  - {indicator}")

    # Show sample values for key indicators
    key_indicators = ['close', 'sma_20', 'rsi', 'macd', 'bb_upper', 'bb_lower', 'volume_ratio']
    available_key_indicators = [col for col in key_indicators if col in df_with_indicators.columns]

    if available_key_indicators:
        print(f"\nSample Values (last 5 rows):")
        print("-" * 40)
        print(df_with_indicators[available_key_indicators].tail().round(2))

    return df_with_indicators


def main():
    """Run all examples"""
    print("IBKR Data Toolkit - Indicator Calculation Examples")
    print("=" * 80)

    try:
        # Run examples
        example_single_symbol()
        example_custom_indicators()
        example_visualization()
        example_batch_processing()
        example_indicator_exploration()

        print("\n" + "="*80)
        print("All examples completed successfully!")
        print("Check the ../reports/ and ../data/processed/ directories for outputs.")

    except ImportError as e:
        print(f"Import error: {e}")
        print("Please ensure all dependencies are installed:")
        print("pip install pandas numpy matplotlib seaborn TA-Lib")
    except Exception as e:
        print(f"Error running examples: {e}")
        print("Please ensure you have sample data available in ../data/cleaned/")


if __name__ == "__main__":
    import numpy as np
    main()