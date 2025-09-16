"""
Enhanced Desktop Application for Time Series Analysis using Tkinter.

This module implements a modern, multi-tab Tkinter desktop application for financial
time series analysis with features such as:
- Company search with selection dialog
- Ticker input with recent selections
- Date range quick selectors
- Data download (threaded) with progress indication
- Analysis options: Opening/Closing prices, First Difference, ACF/PACF, Stationarity Test, Seasonal Decomposition
- Results viewing with Matplotlib embedding and export capabilities
- User settings persistence (chart style, recent tickers, defaults)

The UI is designed using ttk widgets with a contemporary aesthetic, and integrates
Matplotlib charts via FigureCanvasTkAgg for interactive visualization.

Requirements:
    - pandas, numpy, matplotlib, yfinance, statsmodels, tkinter (standard library)

Usage:
    Run this module directly or via launch_app.py.
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, timedelta
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import sys
import os
import threading
import json
from pathlib import Path

# Use TkAgg backend for embedding Matplotlib in Tkinter
matplotlib.use("TkAgg")
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

# Add the project root directory to Python path for src imports
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(project_root)

# Reuse your existing modules (prefer src package; fallback kept for robustness)
try:
    from src.data_utils import download_data_for_ticker, plot_close_prices, plot_open_prices
    from src.analysis_utils import plot_first_difference, plot_acf_pacf, test_stationarity, seasonal_decompose_and_plot
except ImportError:
    from src.data_utils import download_data_for_ticker, plot_close_prices, plot_open_prices
    from src.analysis_utils import plot_first_difference, plot_acf_pacf, test_stationarity, seasonal_decompose_and_plot


class ModernTimeSeriesApp(tk.Tk):
    """
    Modern Tkinter-based desktop application for time series analysis.

    Provides a tabbed UI to:
        - Input/select tickers and date ranges
        - Download OHLCV data (threaded to keep UI responsive)
        - Configure and run multiple analyses
        - View charts and statistical results
        - Export charts
        - Persist user settings across sessions
    """

    def __init__(self):
        """
        Initialize the application, state, styles, and build the UI.
        """
        super().__init__()
        self.title("📈 Modern Time Series Analysis Suite")
        self.geometry("1400x900")
        self.minsize(1200, 700)

        # Configure modern styling and theming
        self.configure_styles()

        # Initialize in-memory state variables
        self.init_data_variables()

        # Load auxiliary resources and settings
        self.load_ticker_data()
        self.load_settings()

        # Build all UI components
        self.create_main_interface()

        # Keyboard shortcuts for power users
        self.setup_keyboard_shortcuts()

        # Center window on the current screen
        self.center_window()

    def configure_styles(self):
        """
        Configure ttk styles and color palette for a modern look and feel.
        """
        self.style = ttk.Style()

        # Use a modern base theme where available
        available_themes = self.style.theme_names()
        if 'clam' in available_themes:
            self.style.theme_use('clam')
        elif 'vista' in available_themes:
            self.style.theme_use('vista')

        # Define color palette for the app
        self.colors = {
            'primary': '#2E3440',        # Dark blue-gray
            'secondary': '#3B4252',      # Lighter blue-gray
            'accent': '#5E81AC',         # Blue
            'success': '#A3BE8C',        # Green
            'warning': '#EBCB8B',        # Yellow
            'error': '#BF616A',          # Red
            'background': '#ECEFF4',     # Light gray
            'surface': '#FFFFFF',        # White
            'text': '#2E3440',           # Dark text
            'text_secondary': '#4C566A', # Gray text
        }

        # Label styles
        self.style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'), foreground=self.colors['primary'])
        self.style.configure('Heading.TLabel', font=('Segoe UI', 10, 'bold'), foreground=self.colors['text'])

        # Button styles
        self.style.configure('Modern.TButton', padding=(10, 5), font=('Segoe UI', 9))
        self.style.configure('Accent.TButton', background=self.colors['accent'], foreground='white',
                             padding=(15, 8), font=('Segoe UI', 9, 'bold'))
        self.style.map('Accent.TButton', background=[('active', '#81A1C1')])

        # Notebook styles
        self.style.configure('Modern.TNotebook', background=self.colors['background'])
        self.style.configure('Modern.TNotebook.Tab', padding=[20, 8], font=('Segoe UI', 9))

    def init_data_variables(self):
        """
        Initialize application state variables used for data and threading.
        """
        self.data = None               # pandas DataFrame with OHLCV
        self.first_diff = None         # pandas Series for first differences
        self.current_ticker = ""       # Currently selected ticker
        self.recent_tickers = []       # Recently used tickers list

        # Thread handles to prevent concurrent operations
        self.download_thread = None
        self.analysis_thread = None

    def load_ticker_data(self):
        """
        Load the company-to-ticker dictionary from dict_file.csv.

        Attempts project root path first; falls back to current directory.
        Initializes an empty DataFrame if file not found.
        """
        dict_file_path = os.path.join(project_root, "dict_file.csv")
        try:
            self.df_dict = pd.read_csv(dict_file_path, header=None, names=["CompanyName", "Ticker"])
        except FileNotFoundError:
            try:
                self.df_dict = pd.read_csv("dict_file.csv", header=None, names=["CompanyName", "Ticker"])
            except FileNotFoundError:
                messagebox.showwarning("Warning", "Ticker dictionary file not found. Company search will be limited.")
                self.df_dict = pd.DataFrame(columns=["CompanyName", "Ticker"])

    def load_settings(self):
        """
        Load user settings from a JSON file in the user's home directory.

        File:
            ~/.time_series_app_settings.json

        Settings keys:
            - recent_tickers: list[str]
            - default_period: str
            - default_analysis: str
            - chart_style: str
        """
        self.settings_file = Path.home() / '.time_series_app_settings.json'
        self.settings = {
            'recent_tickers': [],
            'default_period': '1y',
            'default_analysis': 'Closing Prices',
            'chart_style': 'default',
        }

        try:
            if self.settings_file.exists():
                with open(self.settings_file, 'r') as f:
                    saved_settings = json.load(f)
                self.settings.update(saved_settings)
        except Exception as e:
            # Non-fatal: proceed with defaults if settings cannot be read
            print(f"Could not load settings: {e}")

    def save_settings(self):
        """
        Persist current settings to the settings JSON file.
        """
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(self.settings, f, indent=2)
        except Exception as e:
            print(f"Could not save settings: {e}")

    def create_main_interface(self):
        """
        Build the main window layout including tabs for Data, Analysis, Results, and Settings.
        """
        # Create main container
        main_container = ttk.Frame(self, padding="10")
        main_container.pack(fill=tk.BOTH, expand=True)

        # Title and subtitle section
        self.create_title_section(main_container)

        # Tabbed interface (Notebook)
        self.notebook = ttk.Notebook(main_container, style='Modern.TNotebook')
        self.notebook.pack(fill=tk.BOTH, expand=True, pady=(10, 0))

        # Individual tabs
        self.create_data_tab()
        self.create_analysis_tab()
        self.create_results_tab()
        self.create_settings_tab()

    def create_title_section(self, parent):
        """
        Create the title and subtitle section at the top of the app.

        Args:
            parent: Parent widget to contain the title section.
        """
        title_frame = ttk.Frame(parent)
        title_frame.pack(fill=tk.X, pady=(0, 10))

        # Main title
        title_label = ttk.Label(title_frame, text="Time Series Analysis Suite", style='Title.TLabel')
        title_label.pack(anchor='w')

        # Subtitle for context
        subtitle_label = ttk.Label(
            title_frame,
            text="Professional financial time series analysis and visualization",
            font=('Segoe UI', 9),
            foreground=self.colors['text_secondary']
        )
        subtitle_label.pack(anchor='w', pady=(2, 0))

    def create_data_tab(self):
        """
        Create the Data Input tab UI, including company search, ticker input,
        date range controls, and download controls.
        """
        data_frame = ttk.Frame(self.notebook, padding="15")
        self.notebook.add(data_frame, text="📊 Data Input")

        # Company search section
        search_section = ttk.LabelFrame(data_frame, text="Company Search", padding="10")
        search_section.pack(fill=tk.X, pady=(0, 15))

        # Search input controls
        search_input_frame = ttk.Frame(search_section)
        search_input_frame.pack(fill=tk.X)

        ttk.Label(search_input_frame, text="Company Name:", style='Heading.TLabel').pack(anchor='w')

        self.company_search_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_input_frame, textvariable=self.company_search_var,
                                      font=('Segoe UI', 10), width=50)
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        search_btn = ttk.Button(search_input_frame, text="🔍 Search",
                                command=self.search_company, style='Modern.TButton')
        search_btn.pack(side=tk.RIGHT)

        # Bind Enter key to trigger search
        self.search_entry.bind('<Return>', lambda e: self.search_company())

        # Ticker input section
        ticker_section = ttk.LabelFrame(data_frame, text="Ticker Configuration", padding="10")
        ticker_section.pack(fill=tk.X, pady=(0, 15))

        # Ticker input and recent tickers dropdown
        ticker_frame = ttk.Frame(ticker_section)
        ticker_frame.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(ticker_frame, text="Ticker Symbol:", style='Heading.TLabel').pack(anchor='w')

        ticker_input_frame = ttk.Frame(ticker_frame)
        ticker_input_frame.pack(fill=tk.X, pady=(5, 0))

        self.ticker_var = tk.StringVar(value="^STI")
        self.ticker_entry = ttk.Entry(ticker_input_frame, textvariable=self.ticker_var,
                                      font=('Segoe UI', 10), width=15)
        self.ticker_entry.pack(side=tk.LEFT, padx=(0, 10))

        # Recent tickers dropdown for quick reselection
        self.recent_combo = ttk.Combobox(
            ticker_input_frame,
            values=self.settings.get('recent_tickers', []),
            state='readonly',
            width=20
        )
        self.recent_combo.pack(side=tk.LEFT, padx=(0, 10))
        self.recent_combo.bind('<<ComboboxSelected>>', self.on_recent_ticker_selected)

        # Popular tickers shortcuts
        popular_frame = ttk.Frame(ticker_input_frame)
        popular_frame.pack(side=tk.RIGHT)

        popular_tickers = ["AAPL", "GOOGL", "MSFT", "TSLA", "AMZN", "^SPX", "^IXIC"]
        for ticker in popular_tickers:
            btn = ttk.Button(popular_frame, text=ticker, width=6, command=lambda t=ticker: self.set_ticker(t))
            btn.pack(side=tk.LEFT, padx=2)

        # Date range inputs and quick selectors
        date_frame = ttk.Frame(ticker_section)
        date_frame.pack(fill=tk.X)

        # Start date input
        start_frame = ttk.Frame(date_frame)
        start_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 20))

        ttk.Label(start_frame, text="Start Date:", style='Heading.TLabel').pack(anchor='w')
        self.start_var = tk.StringVar()
        self.start_entry = ttk.Entry(start_frame, textvariable=self.start_var, width=15)
        self.start_entry.pack(anchor='w', pady=(5, 0))

        # End date input
        end_frame = ttk.Frame(date_frame)
        end_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 20))

        ttk.Label(end_frame, text="End Date:", style='Heading.TLabel').pack(anchor='w')
        self.end_var = tk.StringVar()
        self.end_entry = ttk.Entry(end_frame, textvariable=self.end_var, width=15)
        self.end_entry.pack(anchor='w', pady=(5, 0))

        # Quick date selection buttons
        quick_date_frame = ttk.Frame(date_frame)
        quick_date_frame.pack(side=tk.RIGHT)

        ttk.Label(quick_date_frame, text="Quick Select:", style='Heading.TLabel').pack(anchor='w')
        quick_frame = ttk.Frame(quick_date_frame)
        quick_frame.pack(pady=(5, 0))

        date_periods = [("1M", 30), ("3M", 90), ("6M", 180), ("1Y", 365), ("2Y", 730)]
        for label, days in date_periods:
            btn = ttk.Button(quick_frame, text=label, width=4, command=lambda d=days: self.set_date_range(d))
            btn.pack(side=tk.LEFT, padx=2)

        # Initialize with default 1-year range
        self.set_date_range(365)

        # Download section with progress bar and status
        download_section = ttk.Frame(data_frame)
        download_section.pack(fill=tk.X, pady=(15, 0))

        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(download_section, variable=self.progress_var, mode='indeterminate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))

        download_frame = ttk.Frame(download_section)
        download_frame.pack(fill=tk.X)

        self.download_btn = ttk.Button(download_frame, text="📥 Download Data",
                                       command=self.download_data_threaded, style='Accent.TButton')
        self.download_btn.pack(side=tk.LEFT)

        self.status_label = ttk.Label(download_frame, text="Ready to download",
                                      foreground=self.colors['text_secondary'])
        self.status_label.pack(side=tk.LEFT, padx=(15, 0))

    def create_analysis_tab(self):
        """
        Create the Analysis tab UI with analysis type selection and parameters.
        """
        analysis_frame = ttk.Frame(self.notebook, padding="15")
        self.notebook.add(analysis_frame, text="🔬 Analysis")

        # Analysis type section
        analysis_section = ttk.LabelFrame(analysis_frame, text="Analysis Type", padding="10")
        analysis_section.pack(fill=tk.X, pady=(0, 15))

        self.step_var = tk.StringVar(value="Closing Prices")
        analysis_options = [
            "Closing Prices", "Opening Prices", "First Difference",
            "ACF and PACF", "Stationarity Test", "Seasonal Decomposition"
        ]

        # Radio buttons laid out in grid (2 columns)
        for i, option in enumerate(analysis_options):
            rb = ttk.Radiobutton(analysis_section, text=option, variable=self.step_var,
                                 value=option, style='Modern.TRadiobutton')
            rb.grid(row=i // 2, column=i % 2, sticky='w', padx=(0, 30), pady=5)

        # Parameters section (rolling window and lags)
        params_section = ttk.LabelFrame(analysis_frame, text="Parameters", padding="10")
        params_section.pack(fill=tk.X, pady=(0, 15))

        # Rolling window parameter for stationarity test
        window_frame = ttk.Frame(params_section)
        window_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(window_frame, text="Rolling Window (for stationarity test):",
                  style='Heading.TLabel').pack(side=tk.LEFT)
        self.window_var = tk.StringVar(value="12")
        window_spin = ttk.Spinbox(window_frame, from_=1, to=100, width=10, textvariable=self.window_var)
        window_spin.pack(side=tk.LEFT, padx=(10, 0))

        # Lags parameter for ACF/PACF
        lags_frame = ttk.Frame(params_section)
        lags_frame.pack(fill=tk.X)
        ttk.Label(lags_frame, text="Lags (for ACF/PACF):", style='Heading.TLabel').pack(side=tk.LEFT)
        self.lags_var = tk.StringVar(value="40")
        lags_spin = ttk.Spinbox(lags_frame, from_=10, to=100, width=10, textvariable=self.lags_var)
        lags_spin.pack(side=tk.LEFT, padx=(10, 0))

        # Run analysis control
        run_section = ttk.Frame(analysis_frame)
        run_section.pack(fill=tk.X, pady=(15, 0))

        self.run_btn = ttk.Button(run_section, text="▶️ Run Analysis",
                                  command=self.run_analysis_threaded,
                                  style='Accent.TButton', state='disabled')
        self.run_btn.pack()
        self.analysis_status_label = ttk.Label(run_section, text="Load data first",
                                               foreground=self.colors['text_secondary'])
        self.analysis_status_label.pack(pady=(10, 0))

    def create_results_tab(self):
        """
        Create the Results tab comprising chart display and statistical text output.
        """
        results_frame = ttk.Frame(self.notebook, padding="15")
        self.notebook.add(results_frame, text="📈 Results")

        # Paned window to allocate space between chart and text areas
        paned = ttk.PanedWindow(results_frame, orient=tk.VERTICAL)
        paned.pack(fill=tk.BOTH, expand=True)

        # Chart frame with Matplotlib canvas and toolbar
        chart_frame = ttk.LabelFrame(paned, text="Chart", padding="5")
        paned.add(chart_frame, weight=3)

        self.fig_frame = ttk.Frame(chart_frame)
        self.fig_frame.pack(fill=tk.BOTH, expand=True)

        self.canvas = None   # FigureCanvasTkAgg
        self.toolbar = None  # NavigationToolbar2Tk

        # Chart export button
        export_frame = ttk.Frame(chart_frame)
        export_frame.pack(fill=tk.X, pady=(5, 0))
        self.export_btn = ttk.Button(export_frame, text="💾 Export Chart",
                                     command=self.export_chart, state='disabled')
        self.export_btn.pack(side=tk.RIGHT)

        # Text results area (e.g., ADF test output)
        text_frame = ttk.LabelFrame(paned, text="Statistical Results", padding="5")
        paned.add(text_frame, weight=1)

        text_container = ttk.Frame(text_frame)
        text_container.pack(fill=tk.BOTH, expand=True)

        self.text_results = tk.Text(text_container, wrap=tk.WORD, height=8, font=('Consolas', 9))
        text_scrollbar = ttk.Scrollbar(text_container, orient=tk.VERTICAL, command=self.text_results.yview)
        self.text_results.configure(yscrollcommand=text_scrollbar.set)

        self.text_results.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        text_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_settings_tab(self):
        """
        Create the Settings tab for chart style and cache preferences, plus About info.
        """
        settings_frame = ttk.Frame(self.notebook, padding="15")
        self.notebook.add(settings_frame, text="⚙️ Settings")

        # Chart settings (Matplotlib styles)
        chart_section = ttk.LabelFrame(settings_frame, text="Chart Settings", padding="10")
        chart_section.pack(fill=tk.X, pady=(0, 15))

        style_frame = ttk.Frame(chart_section)
        style_frame.pack(fill=tk.X, pady=(0, 10))
        ttk.Label(style_frame, text="Chart Style:", style='Heading.TLabel').pack(side=tk.LEFT)
        self.chart_style_var = tk.StringVar(value=self.settings.get('chart_style', 'default'))
        style_combo = ttk.Combobox(
            style_frame, textvariable=self.chart_style_var,
            values=['default', 'grayscale', 'ggplot', 'dark_background'],
            state='readonly', width=15
        )
        style_combo.pack(side=tk.LEFT, padx=(10, 0))
        style_combo.bind('<<ComboboxSelected>>', self.on_style_changed)

        # Data settings placeholder for future extensibility (e.g., caching)
        data_section = ttk.LabelFrame(settings_frame, text="Data Settings", padding="10")
        data_section.pack(fill=tk.X, pady=(0, 15))

        cache_frame = ttk.Frame(data_section)
        cache_frame.pack(fill=tk.X)
        self.cache_var = tk.BooleanVar(value=True)
        cache_check = ttk.Checkbutton(cache_frame, text="Cache downloaded data", variable=self.cache_var)
        cache_check.pack(anchor='w')

        # About section
        about_section = ttk.LabelFrame(settings_frame, text="About", padding="10")
        about_section.pack(fill=tk.BOTH, expand=True)
        about_text = """Time Series Analysis Suite v2.0
Modern desktop application for financial time series analysis.

Features:
• Interactive company search
• Multiple analysis types
• Professional visualizations
• Export capabilities
• Customizable settings

Built with Python, tkinter, and modern UI principles."""
        about_label = ttk.Label(about_section, text=about_text, justify=tk.LEFT)
        about_label.pack(anchor='w', pady=10)

    def setup_keyboard_shortcuts(self):
        """
        Register keyboard shortcuts for common actions and navigation.
        """
        self.bind('<Alt-1>', lambda e: self.notebook.select(0))  # Data tab
        self.bind('<Alt-2>', lambda e: self.notebook.select(1))  # Analysis tab
        self.bind('<Alt-3>', lambda e: self.notebook.select(2))  # Results tab
        self.bind('<Control-d>', lambda e: self.download_data_threaded())  # Download
        self.bind('<Control-r>', lambda e: self.run_analysis_threaded())   # Run analysis
        self.bind('<Control-s>', lambda e: self.export_chart())            # Save chart

    def center_window(self):
        """
        Center the main application window on the screen.
        """
        self.update_idletasks()
        width = self.winfo_width()
        height = self.winfo_height()
        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def set_ticker(self, ticker: str):
        """
        Set the ticker symbol in the input box.

        Args:
            ticker: The ticker symbol to populate.
        """
        self.ticker_var.set(ticker)

    def set_date_range(self, days: int):
        """
        Set start and end dates based on a relative day count.

        Args:
            days: Number of days prior to today to set as the start date.
        """
        end_date = date.today()
        start_date = end_date - timedelta(days=days)
        self.start_var.set(str(start_date))
        self.end_var.set(str(end_date))

    def on_recent_ticker_selected(self, event=None):
        """
        Handle selection from the recent tickers dropdown.
        """
        selected = self.recent_combo.get()
        if selected:
            self.ticker_var.set(selected)

    def on_style_changed(self, event=None):
        """
        Apply a new Matplotlib style and persist the choice.
        """
        self.settings['chart_style'] = self.chart_style_var.get()
        self.save_settings()

    def add_to_recent_tickers(self, ticker: str):
        """
        Add a ticker to the recent tickers list and save settings.

        Args:
            ticker: Ticker symbol to add.
        """
        if ticker and ticker not in self.settings['recent_tickers']:
            self.settings['recent_tickers'].insert(0, ticker)
            # Keep a maximum of 10 recent tickers
            self.settings['recent_tickers'] = self.settings['recent_tickers'][:10]
            self.recent_combo.configure(values=self.settings['recent_tickers'])
            self.save_settings()

    def search_company(self):
        """
        Search for companies matching the query from the dictionary and act on results.

        - If one result is found, auto-select it.
        - If multiple results are found, show a selection dialog.
        - If none, inform the user.
        """
        query = self.company_search_var.get().strip()
        if not query:
            return

        # Case-insensitive search by company name
        matches = self.df_dict[self.df_dict["CompanyName"].str.contains(query, case=False, na=False)]
        if not matches.empty:
            if len(matches) == 1:
                # Auto-select single match
                row = matches.iloc[0]
                self.ticker_var.set(row["Ticker"])
                self.status_label.config(text=f"Selected: {row['CompanyName']} ({row['Ticker']})")
            else:
                # Multiple matches -> let user choose
                self.show_company_selection_dialog(matches)
        else:
            messagebox.showinfo("No Results", f"No companies found matching '{query}'")

    def show_company_selection_dialog(self, matches: pd.DataFrame):
        """
        Display a modal dialog with a list of matched companies to select from.

        Args:
            matches: DataFrame with columns ['CompanyName', 'Ticker'] for matched results.
        """
        dialog = tk.Toplevel(self)
        dialog.title("Select Company")
        dialog.geometry("600x400")
        dialog.transient(self)
        dialog.grab_set()

        # Center the dialog over the main window
        dialog.update_idletasks()
        x = self.winfo_x() + (self.winfo_width() // 2) - (600 // 2)
        y = self.winfo_y() + (self.winfo_height() // 2) - (400 // 2)
        dialog.geometry(f"600x400+{x}+{y}")

        ttk.Label(dialog, text="Multiple companies found. Select one:", style='Heading.TLabel').pack(pady=10)

        # Treeview with two columns: Company and Ticker
        frame = ttk.Frame(dialog)
        frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        tree = ttk.Treeview(frame, columns=('Company', 'Ticker'), show='headings', height=15)
        tree.heading('Company', text='Company Name')
        tree.heading('Ticker', text='Ticker')
        tree.column('Company', width=450)
        tree.column('Ticker', width=100)

        scrollbar = ttk.Scrollbar(frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Populate results into the tree
        for _, row in matches.iterrows():
            tree.insert('', tk.END, values=(row['CompanyName'], row['Ticker']))

        # Dialog buttons
        button_frame = ttk.Frame(dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        def on_select():
            """
            Handle selection confirmation from the dialog.
            """
            selection = tree.selection()
            if selection:
                item = tree.item(selection[0])
                ticker = item['values'][1]
                company = item['values'][0]
                self.ticker_var.set(ticker)
                self.status_label.config(text=f"Selected: {company} ({ticker})")
                dialog.destroy()

        def on_double_click(event):
            """
            Double-click handler to select an entry quickly.
            """
            on_select()

        tree.bind('<Double-1>', on_double_click)
        ttk.Button(button_frame, text="Select", command=on_select).pack(side=tk.RIGHT, padx=(5, 0))
        ttk.Button(button_frame, text="Cancel", command=dialog.destroy).pack(side=tk.RIGHT)

    def download_data_threaded(self):
        """
        Validate inputs and start a background thread to download data.

        Ensures only one download runs at a time and provides user feedback via UI state.
        """
        # Prevent concurrent downloads
        if self.download_thread and self.download_thread.is_alive():
            return

        ticker = self.ticker_var.get().strip()
        if not ticker:
            messagebox.showwarning("Input Error", "Please enter a ticker symbol")
            return

        start_date = self.start_var.get()
        end_date = self.end_var.get()

        # Validate date format and minimum duration
        try:
            from datetime import datetime
            start = datetime.strptime(start_date, "%Y-%m-%d").date()
            end = datetime.strptime(end_date, "%Y-%m-%d").date()
            if (end - start).days < 30:
                messagebox.showwarning("Date Range Error", "Please select at least 30 days between start and end date.")
                return
        except ValueError:
            messagebox.showerror("Date Format Error", "Please use YYYY-MM-DD format for dates")
            return

        # Start download in a background thread to keep UI responsive
        self.download_thread = threading.Thread(
            target=self.download_data_worker,
            args=(ticker, start_date, end_date),
            daemon=True
        )
        self.download_thread.start()

        # Update UI to indicate progress
        self.download_btn.config(state='disabled', text="⏳ Downloading...")
        self.progress_bar.config(mode='indeterminate')
        self.progress_bar.start()
        self.status_label.config(text="Downloading data...")

    def download_data_worker(self, ticker: str, start_date: str, end_date: str):
        """
        Worker thread to download data and report back to the main thread.

        Args:
            ticker: Symbol to download.
            start_date: Start date string (YYYY-MM-DD).
            end_date: End date string (YYYY-MM-DD).
        """
        try:
            data = download_data_for_ticker(ticker, start_date, end_date)
            if data.empty:
                self.after(0, lambda: self.download_complete(None, "No data found for ticker"))
                return
            self.after(0, lambda: self.download_complete(data, None))
        except Exception as e:
            error_msg = f"Error downloading data: {str(e)}"
            self.after(0, lambda: self.download_complete(None, error_msg))

    def download_complete(self, data: pd.DataFrame | None, error: str | None):
        """
        Handle completion of the data download process.

        Updates UI, enables next steps, and caches data.

        Args:
            data: Downloaded DataFrame or None if error.
            error: Error message or None.
        """
        # Reset progress UI
        self.progress_bar.stop()
        self.progress_bar.config(mode='determinate')
        self.download_btn.config(state='normal', text="📥 Download Data")

        if error:
            self.status_label.config(text=f"Error: {error}")
            messagebox.showerror("Download Error", error)
            return

        # Cache downloaded data and reset analysis cache
        self.data = data
        self.first_diff = None
        self.current_ticker = self.ticker_var.get().strip()

        # Persist and display recent ticker
        self.add_to_recent_tickers(self.current_ticker)

        # Update status and enable analysis
        rows, _ = self.data.shape
        self.status_label.config(text=f"Downloaded {rows} data points for {self.current_ticker}")
        self.run_btn.config(state='normal')
        self.analysis_status_label.config(text="Ready for analysis")

        # Navigate to Analysis tab to proceed
        self.notebook.select(1)

    def run_analysis_threaded(self):
        """
        Start a background thread to execute the selected analysis safely.
        """
        if not hasattr(self, 'data') or self.data is None:
            messagebox.showwarning("No Data", "Please download data first")
            return

        # Prevent concurrent analysis
        if self.analysis_thread and self.analysis_thread.is_alive():
            return

        analysis_type = self.step_var.get()
        self.analysis_thread = threading.Thread(
            target=self.run_analysis_worker,
            args=(analysis_type,),
            daemon=True
        )
        self.analysis_thread.start()

        # Update UI to indicate processing
        self.run_btn.config(state='disabled', text="🔄 Processing...")
        self.analysis_status_label.config(text="Running analysis...")

    def run_analysis_worker(self, analysis_type: str):
        """
        Worker thread to run analysis and update UI in the main thread.

        Args:
            analysis_type: Selected analysis step.
        """
        try:
            fig = None
            text_result = None

            # Apply selected Matplotlib style for consistency
            plt.style.use(self.settings.get('chart_style', 'default'))
            matplotlib.pyplot.style.use(self.settings.get('chart_style', 'default'))

            # Dispatch based on analysis type
            if analysis_type == "Opening Prices":
                fig = plot_open_prices(self.data, title=f"{self.current_ticker} Opening Prices")

            elif analysis_type == "Closing Prices":
                fig = plot_close_prices(self.data, title=f"{self.current_ticker} Closing Prices")

            elif analysis_type == "First Difference":
                fig, first_diff = plot_first_difference(self.data)
                self.first_diff = first_diff

            elif analysis_type == "ACF and PACF":
                if self.first_diff is None:
                    # Require first difference for ACF/PACF to ensure stationarity
                    self.after(0, lambda: self.analysis_complete(None, None, "Please generate First Difference first"))
                    return
                lags = int(self.lags_var.get())
                fig = plot_acf_pacf(self.first_diff, lags=lags)

            elif analysis_type == "Stationarity Test":
                rolling_window = int(self.window_var.get())
                fig, adf_result = test_stationarity(self.data["Close"], rolling_window=rolling_window)
                text_result = adf_result

            elif analysis_type == "Seasonal Decomposition":
                fig = seasonal_decompose_and_plot(self.data)

            # Report completion back to the main thread
            self.after(0, lambda: self.analysis_complete(fig, text_result, None))

        except Exception as e:
            error_msg = f"Analysis error: {str(e)}"
            self.after(0, lambda: self.analysis_complete(None, None, error_msg))

    def analysis_complete(self, fig: Figure | None, text_result: str | None, error: str | None):
        """
        Finalize analysis run: update UI, show results, or display errors.

        Args:
            fig: Matplotlib Figure to display, if any.
            text_result: Textual results (e.g., ADF statistics), if any.
            error: Error message, if any occurred.
        """
        self.run_btn.config(state='normal', text="▶️ Run Analysis")

        if error:
            self.analysis_status_label.config(text=f"Error: {error}")
            messagebox.showerror("Analysis Error", error)
            return

        # Render outputs if available
        if fig:
            self.show_chart(fig)
        if text_result:
            self.show_text_result(text_result)

        self.analysis_status_label.config(text="Analysis complete")

        # Navigate to Results tab
        self.notebook.select(2)

    def show_chart(self, fig: Figure):
        """
        Display a Matplotlib Figure within the Results tab.

        Args:
            fig: The Matplotlib Figure to embed.
        """
        # Remove any existing chart widgets
        for widget in self.fig_frame.winfo_children():
            widget.destroy()

        # Embed the figure using TkAgg canvas
        self.canvas = FigureCanvasTkAgg(fig, master=self.fig_frame)
        self.canvas.draw()

        # Add navigation toolbar for zoom/pan/save
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.fig_frame)
        self.toolbar.update()

        # Pack the widgets into the frame
        self.toolbar.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)

        # Enable chart export button
        self.export_btn.config(state='normal')

    def show_text_result(self, text: str):
        """
        Display textual statistical results in the Results tab.

        Args:
            text: The content to display.
        """
        self.text_results.delete('1.0', tk.END)
        self.text_results.insert('1.0', text)

    def export_chart(self):
        """
        Export the currently displayed chart to an image/PDF/SVG file.

        Shows a file dialog for the user to select destination and format.
        """
        if not self.canvas:
            messagebox.showwarning("No Chart", "No chart to export")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[
                ("PNG files", "*.png"),
                ("PDF files", "*.pdf"),
                ("SVG files", "*.svg"),
                ("All files", "*.*")
            ],
            title="Export Chart"
        )

        if file_path:
            try:
                self.canvas.figure.savefig(file_path, dpi=300, bbox_inches='tight')
                messagebox.showinfo("Export Successful", f"Chart exported to {file_path}")
            except Exception as e:
                messagebox.showerror("Export Error", f"Failed to export chart: {str(e)}")

    def on_closing(self):
        """
        Gracefully handle application close: persist settings and destroy window.
        """
        self.save_settings()
        self.destroy()


if __name__ == "__main__":
    try:
        app = ModernTimeSeriesApp()
        app.protocol("WM_DELETE_WINDOW", app.on_closing)
        app.mainloop()
    except Exception as e:
        # Print full traceback to console; show concise message box
        import traceback
        print("Application Error:")
        print(traceback.format_exc())
        if 'app' in locals():
            messagebox.showerror("Application Error", f"An error occurred: {str(e)}")
