"""
Data utilities for downloading market data and generating simple plots.

Functions here return Matplotlib Figure objects suitable for embedding
in Tkinter via FigureCanvasTkAgg.
"""

import yfinance as yf
from datetime import datetime
from matplotlib.figure import Figure


def download_data_for_ticker(ticker_symbol: str, start_date: str, end_date: str):
    """
    Download OHLCV data for a ticker and date range using yfinance.

    Args:
        ticker_symbol: Ticker symbol (e.g., 'AAPL', '^STI').
        start_date: Start date in 'YYYY-MM-DD' format.
        end_date: End date in 'YYYY-MM-DD' format.

    Returns:
        pandas.DataFrame: DataFrame indexed by datetime with columns:
                          Open, High, Low, Close, Adj Close, Volume.

    Raises:
        Exception: If download fails or no data is returned.
    """
    print(f"Downloading data for {ticker_symbol} from {start_date} to {end_date}...")
    try:
        data = yf.download(ticker_symbol, start=start_date, end=end_date)
        if data.empty:
            raise ValueError(f"No data found for ticker {ticker_symbol}")
        print("Missing values in the dataset:")
        print(data.isnull().sum())
        return data
    except Exception as e:
        raise Exception(f"Failed to download data: {str(e)}")


def plot_close_prices(data, title: str = "Closing Prices", figsize: tuple = (14, 7)) -> Figure:
    """
    Plot the closing price series as a Tkinter-embeddable Matplotlib Figure.

    Args:
        data: DataFrame with a 'Close' column and datetime index.
        title: Title for the chart.
        figsize: Figure size in inches (width, height).

    Returns:
        Figure: The constructed Matplotlib Figure.
    """
    fig = Figure(figsize=figsize, facecolor='white')
    ax = fig.add_subplot(111)
    ax.plot(data.index, data['Close'], linewidth=2, color='#2E86C1')
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Price', fontsize=12)
    ax.grid(True, alpha=0.3)

    # Improve x-axis date formatting for readability
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig


def plot_open_prices(data, title: str = "Opening Prices", figsize: tuple = (14, 7)) -> Figure:
    """
    Plot the opening price series as a Tkinter-embeddable Matplotlib Figure.

    Args:
        data: DataFrame with an 'Open' column and datetime index.
        title: Title for the chart.
        figsize: Figure size in inches (width, height).

    Returns:
        Figure: The constructed Matplotlib Figure.
    """
    fig = Figure(figsize=figsize, facecolor='white')
    ax = fig.add_subplot(111)
    ax.plot(data.index, data['Open'], linewidth=2, color='#28B463')
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Price', fontsize=12)
    ax.grid(True, alpha=0.3)

    # Improve x-axis date formatting for readability
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig