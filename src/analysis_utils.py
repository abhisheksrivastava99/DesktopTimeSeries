"""
Analysis utilities for time series diagnostics and plotting.

Provides Tkinter-embeddable Matplotlib Figure outputs for:
- First difference plotting
- Rolling statistics and Augmented Dickey-Fuller stationarity test
- ACF and PACF plotting
- Seasonal decomposition visualization
"""

from matplotlib.figure import Figure
from statsmodels.tsa.stattools import adfuller
import statsmodels.api as sm
import pandas as pd
import numpy as np


def plot_first_difference(
    data: pd.DataFrame,
    column: str = 'Close',
    title: str = "First Difference of Closing Prices",
    figsize: tuple = (14, 7),
):
    """
    Compute and plot the first difference of a price series.

    Args:
        data: DataFrame with a datetime index and the specified column.
        column: Column name to difference (default: 'Close').
        title: Title for the chart.
        figsize: Figure size in inches (width, height).

    Returns:
        tuple[Figure, pd.Series]: The Matplotlib Figure and the differenced series.
    """
    # Create differenced series and drop initial NaN
    first_diff = data[column].diff().dropna()

    # Build a Figure suitable for embedding in Tkinter canvas
    fig = Figure(figsize=figsize, facecolor='white')
    ax = fig.add_subplot(111)
    ax.plot(first_diff.index, first_diff, linewidth=1.5, color='#E74C3C')
    ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
    ax.set_xlabel('Date', fontsize=12)
    ax.set_ylabel('Difference', fontsize=12)
    ax.grid(True, alpha=0.3)
    ax.axhline(y=0, color='black', linestyle='--', alpha=0.5)

    # Improve x-axis date label layout
    fig.autofmt_xdate()
    fig.tight_layout()
    return fig, first_diff


def test_stationarity(
    timeseries: pd.Series,
    rolling_window: int = 12,
    figsize: tuple = (12, 6),
    title: str = 'Rolling Mean and Standard Deviation'
):
    """
    Plot rolling mean/std and perform the Augmented Dickey-Fuller (ADF) test.

    Args:
        timeseries: Univariate time series with a datetime index.
        rolling_window: Window size for rolling statistics.
        figsize: Figure size in inches (width, height).
        title: Title for the rolling statistics plot.

    Returns:
        tuple[Figure, str]: The figure with rolling statistics and a formatted ADF result string.

    Raises:
        Exception: If an error occurs during computation.
    """
    try:
        # Rolling statistics to visualize stationarity
        rolmean = timeseries.rolling(rolling_window).mean()
        rolstd = timeseries.rolling(rolling_window).std()

        # Construct Figure for embedding
        fig = Figure(figsize=figsize, facecolor='white')
        ax = fig.add_subplot(111)
        ax.plot(timeseries, color='#3498DB', label='Original', linewidth=1)
        ax.plot(rolmean, color='#E74C3C', label=f'Rolling Mean ({rolling_window})', linewidth=2)
        ax.plot(rolstd, color='#2C3E50', label=f'Rolling Std ({rolling_window})', linewidth=2)
        ax.legend(loc='best')
        ax.set_title(title, fontsize=14, fontweight='bold', pad=20)
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel('Value', fontsize=12)
        ax.grid(True, alpha=0.3)
        fig.autofmt_xdate()
        fig.tight_layout()

        # ADF test on non-missing values
        adft = adfuller(timeseries.dropna(), autolag='AIC')

        # Prepare a readable summary of the ADF test results
        output = pd.Series(adft[0:4], index=['Test Statistic', 'p-value', 'Used Lag', 'Number of Observations Used'])
        for key, val in adft[4].items():
            output[f'Critical Value ({key})'] = val

        adf_result_str = "Results of Dickey-Fuller Test:\n" + output.to_string()
        return fig, adf_result_str

    except Exception as e:
        # Wrap and re-raise for consistent error messaging upstream
        raise Exception(f"Error in stationarity test: {str(e)}")


def plot_acf_pacf(
    data: pd.Series,
    lags: int = 40,
    title_prefix: str = 'STI Daily Returns (First Difference)',
    figsize: tuple = (14, 10)
):
    """
    Plot ACF and PACF for a stationary series using Tkinter-embeddable Figure.

    Args:
        data: Stationary series (e.g., first difference of prices).
        lags: Number of lags to attempt to plot.
        title_prefix: Title prefix for chart context.
        figsize: Figure size in inches (width, height).

    Returns:
        Figure: The Matplotlib Figure containing ACF and PACF subplots.

    Raises:
        Exception: If plotting fails.
    """
    try:
        fig = Figure(figsize=figsize, facecolor='white')

        # ACF plot (cap lags for small series to avoid errors)
        ax1 = fig.add_subplot(2, 1, 1)
        sm.graphics.tsa.plot_acf(data.dropna(), lags=min(lags, len(data) // 4), ax=ax1, alpha=0.05)
        ax1.set_title(f'Autocorrelation of {title_prefix}', fontsize=12, fontweight='bold')
        ax1.set_xlabel('Lag', fontsize=10)
        ax1.set_ylabel('Autocorrelation', fontsize=10)
        ax1.grid(True, alpha=0.3)

        # PACF plot
        ax2 = fig.add_subplot(2, 1, 2)
        sm.graphics.tsa.plot_pacf(data.dropna(), lags=min(lags, len(data) // 4), ax=ax2, alpha=0.05)
        ax2.set_title(f'Partial Autocorrelation of {title_prefix}', fontsize=12, fontweight='bold')
        ax2.set_xlabel('Lag', fontsize=10)
        ax2.set_ylabel('Partial Autocorrelation', fontsize=10)
        ax2.grid(True, alpha=0.3)

        fig.tight_layout()
        return fig

    except Exception as e:
        raise Exception(f"Error in ACF/PACF plot: {str(e)}")


def seasonal_decompose_and_plot(
    data: pd.DataFrame,
    column: str = 'Close',
    model: str = 'multiplicative',
    period: int = 5,
    figsize: tuple = (12, 8)
):
    """
    Perform seasonal decomposition and return a multi-panel visualization.

    Automatically adjusts period if the dataset is too short.

    Args:
        data: DataFrame with a datetime index and target column.
        column: Column to decompose (default: 'Close').
        model: Decomposition model, 'additive' or 'multiplicative'.
        period: Seasonal period estimate (adjusted if insufficient data).
        figsize: Figure size in inches (width, height).

    Returns:
        Figure: The Matplotlib Figure with observed, trend, seasonal, and residual components.

    Raises:
        Exception: If decomposition fails.
    """
    try:
        # Adjust period to avoid errors on small datasets
        if len(data) < 2 * period:
            period = max(2, len(data) // 4)

        decomposition = sm.tsa.seasonal_decompose(
            data[column].dropna(),
            model=model,
            period=period,
            extrapolate_trend='freq'
        )

        fig = Figure(figsize=figsize, facecolor='white')

        # Observed series
        ax1 = fig.add_subplot(4, 1, 1)
        decomposition.observed.plot(ax=ax1, color='#3498DB')
        ax1.set_title('Original', fontsize=10, fontweight='bold')
        ax1.grid(True, alpha=0.3)

        # Trend component
        ax2 = fig.add_subplot(4, 1, 2)
        decomposition.trend.plot(ax=ax2, color='#E74C3C')
        ax2.set_title('Trend', fontsize=10, fontweight='bold')
        ax2.grid(True, alpha=0.3)

        # Seasonal component
        ax3 = fig.add_subplot(4, 1, 3)
        decomposition.seasonal.plot(ax=ax3, color='#F39C12')
        ax3.set_title('Seasonal', fontsize=10, fontweight='bold')
        ax3.grid(True, alpha=0.3)

        # Residual component
        ax4 = fig.add_subplot(4, 1, 4)
        decomposition.resid.plot(ax=ax4, color='#9B59B6')
        ax4.set_title('Residuals', fontsize=10, fontweight='bold')
        ax4.grid(True, alpha=0.3)

        fig.tight_layout()
        return fig

    except Exception as e:
        raise Exception(f"Error in seasonal decomposition: {str(e)}")
