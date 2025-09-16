# Time Series Analysis Suite (Desktop)

A modern Tkinter-based desktop application for financial time series analysis with professional visualizations and responsive UX. Analyze OHLCV data, run diagnostics, and export charts with a clean, multi-tab interface.

Note for macOS

- Use the latest stable Python version on macOS to avoid Tkinter/Matplotlib backend issues and ensure Apple silicon compatibility. Install from python.org or via pyenv.


## Features

- Company search with selection dialog from dict_file.csv.
- Ticker input with recent selections and popular shortcuts.
- Date range inputs with quick presets (1M, 3M, 6M, 1Y, 2Y).
- Threaded data download to keep the UI responsive.
- Analyses: Opening/Closing Prices, First Difference, ACF/PACF, Stationarity (ADF), Seasonal Decomposition.
- Results tab with embedded Matplotlib charts and export (PNG/PDF/SVG).
- Persistent settings (chart style, recent tickers).


## Project structure

- enhanced_desktop_app.py — Main Tkinter application.
- launch_app.py — Dependency check and launcher.
- src/
    - data_utils.py — yfinance download and basic plots.
    - analysis_utils.py — diagnostics: first diff, ACF/PACF, ADF, seasonal decomposition.
- dict_file.csv — CompanyName,Ticker mapping for search.


## Requirements

- Python 3.10+ (latest recommended on macOS).
- Packages:
    - pandas
    - numpy
    - matplotlib
    - yfinance
    - statsmodels

Create requirements_enhanced.txt:

- pandas
- numpy
- matplotlib
- yfinance
- statsmodels


## Setup

1) Clone the repository

- git clone <repo-url>
- cd <repo-folder>

2) Create and activate a virtual environment

- python3 -m venv .venv
- source .venv/bin/activate  \# macOS/Linux
- .venv\Scripts\activate     \# Windows

3) Install dependencies

- pip install -r requirements_enhanced.txt

4) Verify Tkinter backend

- python -c "import tkinter; import matplotlib; print('OK')"

If Tkinter is missing on Linux, install system packages (e.g., sudo apt-get install python3-tk). On macOS, prefer the latest Python from python.org.

## Running the app

Option A: Launcher (recommended)

- python launch_app.py

Option B: Direct

- python enhanced_desktop_app.py

The app workflow:

- Data Input: Search/select company, set ticker and dates, download data.
- Analysis: Pick method and parameters (rolling window, lags).
- Results: View chart, read stats, export figure.

Keyboard shortcuts:

- Alt+1 → Data tab
- Alt+2 → Analysis tab
- Alt+3 → Results tab
- Ctrl+D → Download data
- Ctrl+R → Run analysis
- Ctrl+S → Save chart


## Ticker dictionary

Provide dict_file.csv with headerless rows: CompanyName,Ticker.

Example:

- Apple Inc,AAPL
- Microsoft Corp,MSFT

Place it at project root (alongside enhanced_desktop_app.py). The app also attempts the current working directory if not found at root.

## Common issues

- Empty data:
    - Verify ticker and date range; not all symbols have full history.
- Date format:
    - Use YYYY-MM-DD (e.g., 2023-01-01).
- ACF/PACF not available:
    - Run “First Difference” before “ACF and PACF.”
- macOS TkAgg errors:
    - Use the latest Python from python.org and ensure Tcl/Tk is bundled.


## Packaging (optional)

Create a standalone app with PyInstaller:

- pip install pyinstaller
- pyinstaller --noconfirm --clean --onefile --windowed enhanced_desktop_app.py

Notes:

- Add data files if needed (e.g., --add-data dict_file.csv:.).
- Test on a clean machine/VM to verify assets and styles bundle correctly.


## Development tips

- Keep functions small with Google-style docstrings for IDE/documentation support.
- Return Matplotlib Figure objects for easy Tkinter embedding.
- Use background threads for long tasks; update UI on the main thread with after().


## License

MIT License. See LICENSE for details.

## Acknowledgements

- yfinance for market data.
- statsmodels for time series tools.
- Matplotlib for plotting.
- Tkinter for the desktop UI.