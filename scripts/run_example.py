#!/usr/bin/env python3
"""
Simple Example Runner for IBKR Data Toolkit

This script demonstrates the simplest way to get started with the toolkit.
Perfect for testing and learning.
"""

import sys
import os

# Add src to path
project_root = os.path.dirname(os.path.dirname(__file__))  # Go up one level from scripts/
sys.path.insert(0, os.path.join(project_root, 'src'))

def simple_example():
    """
    The simplest possible example - one function call does everything!
    """
    print("🚀 IBKR Data Toolkit - Simple Example")
    print("=" * 50)

    try:
        from main import IBKRPipeline

        # Create and run pipeline with minimal configuration
        pipeline = IBKRPipeline(verbose=True)

        print("\n📊 Running complete pipeline for AAPL (5 days)...")
        print("This will:")
        print("1. 📥 Fetch 5 days of AAPL data from IBKR")
        print("2. 🧹 Clean and validate the data")
        print("3. 📈 Calculate 60+ technical indicators")
        print("4. 📊 Create visualizations")
        print("5. 📋 Generate reports")
        print("\nMake sure TWS/Gateway is running first!")

        input("\nPress Enter to continue (or Ctrl+C to cancel)...")

        # Run the pipeline
        success = pipeline.run_full_pipeline(
            symbols=['AAPL'],           # Just one symbol
            duration='5 D',             # Just 5 days
            create_visualizations=True  # Create charts
        )

        if success:
            print("\n✅ SUCCESS! Check these directories:")
            print(f"📁 {os.path.join(os.getcwd(), 'data', 'raw')} - Raw IBKR data")
            print(f"📁 {os.path.join(os.getcwd(), 'data', 'cleaned')} - Cleaned data")
            print(f"📁 {os.path.join(os.getcwd(), 'data', 'processed')} - Data with 60+ indicators")
            print(f"📁 {os.path.join(os.getcwd(), 'visualizations')} - Technical analysis charts")
            print(f"📁 {os.path.join(os.getcwd(), 'reports')} - Detailed reports")
            print("\n🎉 You now have analysis-ready data with technical indicators!")
        else:
            print("\n❌ Pipeline failed - check the logs in logs/ directory")

    except KeyboardInterrupt:
        print("\n⚠️ Cancelled by user")
    except ImportError:
        print("\n❌ Import error - make sure to install dependencies:")
        print("pip install -r requirements.txt")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\nTroubleshooting:")
        print("1. Is TWS/Gateway running?")
        print("2. Are API connections enabled in TWS?")
        print("3. Did you install requirements.txt?")

if __name__ == "__main__":
    simple_example()