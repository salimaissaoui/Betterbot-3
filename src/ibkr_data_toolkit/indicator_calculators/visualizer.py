#!/usr/bin/env python3
"""
Indicator Visualizer for IBKR Data Toolkit

This module provides visualization capabilities for technical indicators
calculated by the IndicatorCalculator.

Dependencies:
    pip install matplotlib seaborn plotly

Usage:
    from ibkr_data_toolkit.indicator_calculators import IndicatorVisualizer

    visualizer = IndicatorVisualizer()
    visualizer.plot_comprehensive_chart(df, symbol='AAPL')
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.patches import Rectangle
import seaborn as sns
from datetime import datetime
import warnings

warnings.filterwarnings('ignore')

try:
    import plotly.graph_objects as go
    from plotly.subplots import make_subplots
    import plotly.express as px
    PLOTLY_AVAILABLE = True
except ImportError:
    PLOTLY_AVAILABLE = False
    print("Warning: Plotly not available. Some interactive features will be disabled.")

# Set style
plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


class IndicatorVisualizer:
    """
    Comprehensive visualization toolkit for technical indicators
    """

    def __init__(self, style='dark', figsize=(15, 12)):
        """
        Initialize the visualizer

        Args:
            style: Plot style ('dark', 'light', 'classic')
            figsize: Default figure size
        """
        self.style = style
        self.figsize = figsize
        self.colors = self._get_color_scheme()

        # Set matplotlib style
        if style == 'dark':
            plt.style.use('dark_background')
        elif style == 'light':
            plt.style.use('seaborn-v0_8-whitegrid')

    def _get_color_scheme(self):
        """Get color scheme based on style"""
        if self.style == 'dark':
            return {
                'price': '#00D4AA',
                'ma_short': '#FFD700',
                'ma_long': '#FF6B6B',
                'volume': '#4ECDC4',
                'rsi': '#45B7D1',
                'macd': '#96CEB4',
                'bb_upper': '#FFEAA7',
                'bb_lower': '#FFEAA7',
                'signals_buy': '#00B894',
                'signals_sell': '#E17055'
            }
        else:
            return {
                'price': '#2E8B57',
                'ma_short': '#FF8C00',
                'ma_long': '#DC143C',
                'volume': '#4682B4',
                'rsi': '#9370DB',
                'macd': '#32CD32',
                'bb_upper': '#DAA520',
                'bb_lower': '#DAA520',
                'signals_buy': '#228B22',
                'signals_sell': '#B22222'
            }

    def prepare_data(self, df):
        """Prepare data for visualization"""
        df = df.copy()

        # Ensure date column
        if 'date' in df.columns:
            df['date'] = pd.to_datetime(df['date'])
            df.set_index('date', inplace=True)
        elif df.index.dtype != 'datetime64[ns]':
            try:
                df.index = pd.to_datetime(df.index)
            except:
                print("Warning: Could not convert index to datetime")

        return df

    def plot_price_and_volume(self, df, symbol='', ax1=None, ax2=None):
        """Plot price and volume"""
        if ax1 is None or ax2 is None:
            fig, (ax1, ax2) = plt.subplots(2, 1, figsize=self.figsize, height_ratios=[3, 1])

        # Price plot
        ax1.plot(df.index, df['close'], color=self.colors['price'], linewidth=2, label='Close Price')

        # Moving averages
        if 'sma_20' in df.columns:
            ax1.plot(df.index, df['sma_20'], color=self.colors['ma_short'], alpha=0.7, label='SMA 20')
        if 'sma_50' in df.columns:
            ax1.plot(df.index, df['sma_50'], color=self.colors['ma_long'], alpha=0.7, label='SMA 50')

        # Bollinger Bands
        if all(col in df.columns for col in ['bb_upper', 'bb_lower']):
            ax1.plot(df.index, df['bb_upper'], color=self.colors['bb_upper'], alpha=0.5, linestyle='--')
            ax1.plot(df.index, df['bb_lower'], color=self.colors['bb_lower'], alpha=0.5, linestyle='--')
            ax1.fill_between(df.index, df['bb_upper'], df['bb_lower'], alpha=0.1, color=self.colors['bb_upper'])

        # Trading signals
        if 'buy_signal' in df.columns:
            buy_signals = df[df['buy_signal'] == 1]
            ax1.scatter(buy_signals.index, buy_signals['close'], color=self.colors['signals_buy'],
                       marker='^', s=100, label='Buy Signal', zorder=5)

        if 'sell_signal' in df.columns:
            sell_signals = df[df['sell_signal'] == 1]
            ax1.scatter(sell_signals.index, sell_signals['close'], color=self.colors['signals_sell'],
                       marker='v', s=100, label='Sell Signal', zorder=5)

        ax1.set_title(f'{symbol} Price Chart with Technical Indicators', fontsize=16, fontweight='bold')
        ax1.set_ylabel('Price ($)', fontsize=12)
        ax1.legend(loc='upper left')
        ax1.grid(True, alpha=0.3)

        # Volume plot
        ax2.bar(df.index, df['volume'], color=self.colors['volume'], alpha=0.6)
        if 'volume_sma_20' in df.columns:
            ax2.plot(df.index, df['volume_sma_20'], color='red', alpha=0.8, label='Volume MA 20')

        ax2.set_ylabel('Volume', fontsize=12)
        ax2.legend()
        ax2.grid(True, alpha=0.3)

        return ax1, ax2

    def plot_momentum_indicators(self, df, symbol=''):
        """Plot momentum indicators (RSI, Stochastic, MACD)"""
        fig, axes = plt.subplots(3, 1, figsize=self.figsize, height_ratios=[1, 1, 1])

        # RSI
        if 'rsi' in df.columns:
            axes[0].plot(df.index, df['rsi'], color=self.colors['rsi'], linewidth=2)
            axes[0].axhline(y=70, color='red', linestyle='--', alpha=0.7, label='Overbought (70)')
            axes[0].axhline(y=30, color='green', linestyle='--', alpha=0.7, label='Oversold (30)')
            axes[0].axhline(y=50, color='gray', linestyle='-', alpha=0.5)
            axes[0].fill_between(df.index, 70, 100, alpha=0.1, color='red')
            axes[0].fill_between(df.index, 0, 30, alpha=0.1, color='green')
            axes[0].set_title(f'{symbol} RSI (14)', fontweight='bold')
            axes[0].set_ylabel('RSI')
            axes[0].set_ylim(0, 100)
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)

        # Stochastic
        if all(col in df.columns for col in ['stoch_k', 'stoch_d']):
            axes[1].plot(df.index, df['stoch_k'], color='blue', linewidth=2, label='%K')
            axes[1].plot(df.index, df['stoch_d'], color='red', linewidth=2, label='%D')
            axes[1].axhline(y=80, color='red', linestyle='--', alpha=0.7)
            axes[1].axhline(y=20, color='green', linestyle='--', alpha=0.7)
            axes[1].fill_between(df.index, 80, 100, alpha=0.1, color='red')
            axes[1].fill_between(df.index, 0, 20, alpha=0.1, color='green')
            axes[1].set_title(f'{symbol} Stochastic Oscillator', fontweight='bold')
            axes[1].set_ylabel('Stochastic')
            axes[1].set_ylim(0, 100)
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)

        # MACD
        if all(col in df.columns for col in ['macd', 'macd_signal', 'macd_histogram']):
            axes[2].plot(df.index, df['macd'], color=self.colors['macd'], linewidth=2, label='MACD')
            axes[2].plot(df.index, df['macd_signal'], color='red', linewidth=2, label='Signal')

            # MACD Histogram
            colors = ['green' if x >= 0 else 'red' for x in df['macd_histogram']]
            axes[2].bar(df.index, df['macd_histogram'], color=colors, alpha=0.3, label='Histogram')

            axes[2].axhline(y=0, color='black', linestyle='-', alpha=0.5)
            axes[2].set_title(f'{symbol} MACD', fontweight='bold')
            axes[2].set_ylabel('MACD')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)

        plt.tight_layout()
        return fig, axes

    def plot_volatility_indicators(self, df, symbol=''):
        """Plot volatility indicators"""
        fig, axes = plt.subplots(2, 1, figsize=self.figsize, height_ratios=[2, 1])

        # Price with Bollinger Bands and Keltner Channels
        axes[0].plot(df.index, df['close'], color=self.colors['price'], linewidth=2, label='Close Price')

        # Bollinger Bands
        if all(col in df.columns for col in ['bb_upper', 'bb_middle', 'bb_lower']):
            axes[0].plot(df.index, df['bb_upper'], color='blue', alpha=0.7, label='BB Upper')
            axes[0].plot(df.index, df['bb_middle'], color='blue', alpha=0.7, label='BB Middle')
            axes[0].plot(df.index, df['bb_lower'], color='blue', alpha=0.7, label='BB Lower')
            axes[0].fill_between(df.index, df['bb_upper'], df['bb_lower'], alpha=0.1, color='blue')

        # Keltner Channels
        if all(col in df.columns for col in ['keltner_upper', 'keltner_middle', 'keltner_lower']):
            axes[0].plot(df.index, df['keltner_upper'], color='red', alpha=0.7, linestyle='--', label='KC Upper')
            axes[0].plot(df.index, df['keltner_middle'], color='red', alpha=0.7, linestyle='--', label='KC Middle')
            axes[0].plot(df.index, df['keltner_lower'], color='red', alpha=0.7, linestyle='--', label='KC Lower')

        axes[0].set_title(f'{symbol} Volatility Indicators', fontweight='bold')
        axes[0].set_ylabel('Price ($)')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # ATR
        if 'atr' in df.columns:
            axes[1].plot(df.index, df['atr'], color='purple', linewidth=2, label='ATR')
            axes[1].set_title('Average True Range (ATR)', fontweight='bold')
            axes[1].set_ylabel('ATR')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        return fig, axes

    def plot_volume_analysis(self, df, symbol=''):
        """Plot volume analysis"""
        fig, axes = plt.subplots(3, 1, figsize=self.figsize, height_ratios=[1, 1, 1])

        # Volume with moving average
        axes[0].bar(df.index, df['volume'], color=self.colors['volume'], alpha=0.6, label='Volume')
        if 'volume_sma_20' in df.columns:
            axes[0].plot(df.index, df['volume_sma_20'], color='red', linewidth=2, label='Volume MA 20')
        axes[0].set_title(f'{symbol} Volume Analysis', fontweight='bold')
        axes[0].set_ylabel('Volume')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # On Balance Volume
        if 'obv' in df.columns:
            axes[1].plot(df.index, df['obv'], color='green', linewidth=2, label='OBV')
            axes[1].set_title('On Balance Volume (OBV)', fontweight='bold')
            axes[1].set_ylabel('OBV')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)

        # Accumulation/Distribution Line
        if 'ad_line' in df.columns:
            axes[2].plot(df.index, df['ad_line'], color='orange', linewidth=2, label='A/D Line')
            axes[2].set_title('Accumulation/Distribution Line', fontweight='bold')
            axes[2].set_ylabel('A/D Line')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)

        plt.tight_layout()
        return fig, axes

    def plot_comprehensive_chart(self, df, symbol='', save_path=None):
        """Create a comprehensive chart with all indicators"""
        df = self.prepare_data(df)

        # Create subplot structure
        fig = plt.figure(figsize=(20, 16))
        gs = fig.add_gridspec(4, 2, height_ratios=[3, 1, 1, 1], hspace=0.3, wspace=0.3)

        # Main price chart (spans both columns)
        ax_price = fig.add_subplot(gs[0, :])
        ax_volume = fig.add_subplot(gs[1, :], sharex=ax_price)

        # Momentum indicators
        ax_rsi = fig.add_subplot(gs[2, 0], sharex=ax_price)
        ax_macd = fig.add_subplot(gs[2, 1], sharex=ax_price)

        # Volume indicators
        ax_obv = fig.add_subplot(gs[3, 0], sharex=ax_price)
        ax_ad = fig.add_subplot(gs[3, 1], sharex=ax_price)

        # Plot price and volume
        self.plot_price_and_volume(df, symbol, ax_price, ax_volume)

        # RSI
        if 'rsi' in df.columns:
            ax_rsi.plot(df.index, df['rsi'], color=self.colors['rsi'], linewidth=2)
            ax_rsi.axhline(y=70, color='red', linestyle='--', alpha=0.7)
            ax_rsi.axhline(y=30, color='green', linestyle='--', alpha=0.7)
            ax_rsi.set_title('RSI (14)', fontweight='bold')
            ax_rsi.set_ylabel('RSI')
            ax_rsi.set_ylim(0, 100)
            ax_rsi.grid(True, alpha=0.3)

        # MACD
        if all(col in df.columns for col in ['macd', 'macd_signal', 'macd_histogram']):
            ax_macd.plot(df.index, df['macd'], color=self.colors['macd'], linewidth=2, label='MACD')
            ax_macd.plot(df.index, df['macd_signal'], color='red', linewidth=2, label='Signal')
            colors = ['green' if x >= 0 else 'red' for x in df['macd_histogram']]
            ax_macd.bar(df.index, df['macd_histogram'], color=colors, alpha=0.3)
            ax_macd.axhline(y=0, color='black', linestyle='-', alpha=0.5)
            ax_macd.set_title('MACD', fontweight='bold')
            ax_macd.set_ylabel('MACD')
            ax_macd.legend()
            ax_macd.grid(True, alpha=0.3)

        # OBV
        if 'obv' in df.columns:
            ax_obv.plot(df.index, df['obv'], color='green', linewidth=2)
            ax_obv.set_title('On Balance Volume', fontweight='bold')
            ax_obv.set_ylabel('OBV')
            ax_obv.grid(True, alpha=0.3)

        # A/D Line
        if 'ad_line' in df.columns:
            ax_ad.plot(df.index, df['ad_line'], color='orange', linewidth=2)
            ax_ad.set_title('Accumulation/Distribution', fontweight='bold')
            ax_ad.set_ylabel('A/D Line')
            ax_ad.grid(True, alpha=0.3)

        # Format x-axis
        for ax in [ax_price, ax_volume, ax_rsi, ax_macd, ax_obv, ax_ad]:
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
            ax.xaxis.set_major_locator(mdates.MonthLocator(interval=1))

        plt.suptitle(f'{symbol} Comprehensive Technical Analysis', fontsize=20, fontweight='bold')

        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')

        return fig

    def plot_interactive_chart(self, df, symbol=''):
        """Create interactive chart using Plotly"""
        if not PLOTLY_AVAILABLE:
            print("Plotly not available. Please install plotly for interactive charts.")
            return None

        df = self.prepare_data(df)

        # Create subplots
        fig = make_subplots(
            rows=4, cols=1,
            shared_xaxes=True,
            vertical_spacing=0.05,
            row_heights=[0.5, 0.2, 0.15, 0.15],
            subplot_titles=[
                f'{symbol} Price Chart',
                'Volume',
                'RSI',
                'MACD'
            ]
        )

        # Candlestick chart
        fig.add_trace(
            go.Candlestick(
                x=df.index,
                open=df['open'],
                high=df['high'],
                low=df['low'],
                close=df['close'],
                name='Price'
            ),
            row=1, col=1
        )

        # Moving averages
        if 'sma_20' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['sma_20'], name='SMA 20', line=dict(color='orange')),
                row=1, col=1
            )

        if 'sma_50' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['sma_50'], name='SMA 50', line=dict(color='red')),
                row=1, col=1
            )

        # Volume
        fig.add_trace(
            go.Bar(x=df.index, y=df['volume'], name='Volume', marker_color='lightblue'),
            row=2, col=1
        )

        # RSI
        if 'rsi' in df.columns:
            fig.add_trace(
                go.Scatter(x=df.index, y=df['rsi'], name='RSI', line=dict(color='purple')),
                row=3, col=1
            )
            fig.add_hline(y=70, line_dash="dash", line_color="red", row=3, col=1)
            fig.add_hline(y=30, line_dash="dash", line_color="green", row=3, col=1)

        # MACD
        if all(col in df.columns for col in ['macd', 'macd_signal']):
            fig.add_trace(
                go.Scatter(x=df.index, y=df['macd'], name='MACD', line=dict(color='blue')),
                row=4, col=1
            )
            fig.add_trace(
                go.Scatter(x=df.index, y=df['macd_signal'], name='Signal', line=dict(color='red')),
                row=4, col=1
            )

        # Update layout
        fig.update_layout(
            title=f'{symbol} Interactive Technical Analysis',
            xaxis_rangeslider_visible=False,
            height=800,
            showlegend=True
        )

        return fig

    def create_indicator_heatmap(self, df, indicators=None):
        """Create a correlation heatmap of indicators"""
        if indicators is None:
            # Auto-select numeric indicators
            indicators = [col for col in df.columns if col not in ['date', 'symbol'] and df[col].dtype in ['float64', 'int64']]

        # Calculate correlation matrix
        corr_matrix = df[indicators].corr()

        # Create heatmap
        plt.figure(figsize=(12, 10))
        sns.heatmap(corr_matrix, annot=True, cmap='coolwarm', center=0,
                   square=True, fmt='.2f', cbar_kws={'shrink': 0.8})
        plt.title('Technical Indicators Correlation Matrix', fontsize=16, fontweight='bold')
        plt.tight_layout()

        return plt.gcf()

    def plot_signal_analysis(self, df, symbol=''):
        """Plot trading signal analysis"""
        df = self.prepare_data(df)

        fig, axes = plt.subplots(2, 1, figsize=self.figsize, height_ratios=[3, 1])

        # Price with signals
        axes[0].plot(df.index, df['close'], color=self.colors['price'], linewidth=2, label='Close Price')

        # Buy/Sell signals
        if 'buy_signal' in df.columns:
            buy_signals = df[df['buy_signal'] == 1]
            axes[0].scatter(buy_signals.index, buy_signals['close'], color=self.colors['signals_buy'],
                           marker='^', s=100, label='Buy Signal', zorder=5)

        if 'sell_signal' in df.columns:
            sell_signals = df[df['sell_signal'] == 1]
            axes[0].scatter(sell_signals.index, sell_signals['close'], color=self.colors['signals_sell'],
                           marker='v', s=100, label='Sell Signal', zorder=5)

        axes[0].set_title(f'{symbol} Trading Signals Analysis', fontweight='bold')
        axes[0].set_ylabel('Price ($)')
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        # Signal strength
        signal_columns = [col for col in df.columns if 'signal' in col.lower() or col in ['rsi', 'macd', 'stoch_k']]
        if signal_columns:
            for i, col in enumerate(signal_columns[:3]):  # Limit to 3 indicators
                axes[1].plot(df.index, df[col], alpha=0.7, label=col)

        axes[1].set_title('Signal Strength Indicators', fontweight='bold')
        axes[1].set_ylabel('Value')
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        plt.tight_layout()
        return fig, axes


def main():
    """Example usage of the IndicatorVisualizer"""
    import os
    import glob

    print("IBKR Indicator Visualizer - Example Usage")
    print("=" * 50)

    # Initialize visualizer
    visualizer = IndicatorVisualizer(style='dark', figsize=(15, 12))

    # Look for data with indicators
    data_path = "../../../data/cleaned/"
    if not os.path.exists(data_path):
        data_path = "../data/cleaned/"

    if os.path.exists(data_path):
        csv_files = glob.glob(os.path.join(data_path, "*.csv"))

        if csv_files:
            # Process first available file
            file_path = csv_files[0]
            symbol = os.path.basename(file_path).split('_')[1] if '_' in file_path else 'Unknown'

            print(f"Visualizing: {file_path}")
            print(f"Symbol: {symbol}")

            # Load data
            df = pd.read_csv(file_path)

            # Create comprehensive chart
            fig = visualizer.plot_comprehensive_chart(df, symbol=symbol)
            output_path = f"../../../reports/comprehensive_chart_{symbol}.png"
            os.makedirs(os.path.dirname(output_path), exist_ok=True)
            plt.savefig(output_path, dpi=300, bbox_inches='tight')
            print(f"Comprehensive chart saved to: {output_path}")

            # Create interactive chart if Plotly is available
            if PLOTLY_AVAILABLE:
                interactive_fig = visualizer.plot_interactive_chart(df, symbol=symbol)
                if interactive_fig:
                    interactive_fig.show()

            plt.show()

        else:
            print(f"No CSV files found in {data_path}")
    else:
        print(f"Data directory not found: {data_path}")


if __name__ == "__main__":
    main()