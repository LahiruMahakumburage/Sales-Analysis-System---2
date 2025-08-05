import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
from collections import defaultdict
from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import csv
import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import tempfile
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from fpdf import FPDF
from tkinter import font

APP_BG_COLOR = "#f2f2f2"
APP_BG2_COLOR = "#333333"  # Slightly darker background for main screen for better contrast
BTN_COLOR = "#004080"
BTN_TEXT_COLOR = "white"
FONT_TITLE = ("Helvetica", 16, "bold")
FONT_NORMAL = ("Helvetica", 10)
FONT_BOLD = ("Helvetica", 10, "bold") # Added for labels


# ----- Models -----
class Sale:
    def __init__(self, branch: str, product: str, date: str, quantity: int, price: float):
        self.branch = branch
        self.product = product
        self.date = datetime.strptime(date, '%Y-%m-%d')
        self.quantity = quantity
        self.price = price

    @property
    def total(self):
        return self.quantity * self.price

# ----- User Authentication -----
USERS = {
    "admin": "admin123",
    "user": "user123",
    "Lahiru": "1234"
}

# ----- Analysis Strategy Interface -----
class AnalysisStrategy(ABC):
    @abstractmethod
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        pass

    @abstractmethod
    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        pass

# ----- Analysis Strategies -----
class MonthlyBranchSalesAnalysis(AnalysisStrategy):
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        self.chart_data = defaultdict(float)
        for sale in sales:
            if filter_branch and filter_branch != "All Branches" and sale.branch != filter_branch:
                continue
            key = (sale.branch, sale.date.strftime('%Y-%m'))
            self.chart_data[key] += sale.total
        return "\n".join([f"Branch: {k[0]}, Month: {k[1]}, Total Sales: {v:.2f}" for k, v in self.chart_data.items()])

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return {f"{k[0]}-{k[1]}": v for k, v in self.chart_data.items()}

class PriceAnalysis(AnalysisStrategy):
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        self.chart_data = defaultdict(list)
        for sale in sales:
            if filter_branch and filter_branch != "All Branches" and sale.branch != filter_branch:
                continue
            self.chart_data[sale.product].append(sale.price)
        return "\n".join([f"Product: {p}, Avg Price: {sum(pr)/len(pr):.2f}" for p, pr in self.chart_data.items()])

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return {p: sum(pr)/len(pr) for p, pr in self.chart_data.items()}

class WeeklySalesAnalysis(AnalysisStrategy):
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        self.chart_data = defaultdict(float)
        for sale in sales:
            if filter_branch and filter_branch != "All Branches" and sale.branch != filter_branch:
                continue
            week = sale.date.strftime('%Y-W%U')
            self.chart_data[week] += sale.total
        return "\n".join([f"Week: {w}, Total Sales: {t:.2f}" for w, t in self.chart_data.items()])

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return dict(self.chart_data)

class ProductPreferenceAnalysis(AnalysisStrategy):
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        self.chart_data = defaultdict(int)
        for sale in sales:
            if filter_branch and filter_branch != "All Branches" and sale.branch != filter_branch:
                continue
            self.chart_data[sale.product] += sale.quantity
        sorted_counts = sorted(self.chart_data.items(), key=lambda x: x[1], reverse=True)
        return "\n".join([f"{p}: {q} sold" for p, q in sorted_counts])

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return dict(self.chart_data)

class SalesDistributionAnalysis(AnalysisStrategy):
    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        self.chart_data = defaultdict(int)
        for sale in sales:
            if filter_branch and filter_branch != "All Branches" and sale.branch != filter_branch:
                continue
            if sale.total < 100:
                self.chart_data['<100'] += 1
            elif sale.total < 500:
                self.chart_data['100-499'] += 1
            else:
                self.chart_data['500+'] += 1
        return "\n".join([f"{r}: {c} transactions" for r, c in self.chart_data.items()])

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return dict(self.chart_data)

# ----- Analyzer Context -----
class SalesAnalyzer:
    def __init__(self, strategy: AnalysisStrategy):
        self.strategy = strategy

    def set_strategy(self, strategy: AnalysisStrategy):
        self.strategy = strategy

    def analyze(self, sales: List[Sale], filter_branch: Optional[str] = None) -> str:
        return self.strategy.analyze(sales, filter_branch)

    def get_chart_data(self, sales: List[Sale], filter_branch: Optional[str] = None) -> Dict:
        return self.strategy.get_chart_data(sales, filter_branch)

# ----- CSV Loader -----
def load_sales_from_csv(filepath: str) -> List[Sale]:
    sales = []
    with open(filepath, newline='') as csvfile:
        reader = csv.DictReader(csvfile)
        for row in reader:
            try:
                sale = Sale(
                    branch=row['Branch'],
                    product=row['Product'],
                    date=row['Date'],
                    quantity=int(row['Quantity']),
                    price=float(row['Price'])
                )
                sales.append(sale)
            except Exception:
                continue
    return sales

# ----- GUI Application -----
class SalesApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Sampath Food City")
        self.sales = []
        self.analyzer = SalesAnalyzer(MonthlyBranchSalesAnalysis())
        self.current_figure = None # Store the current matplotlib figure
        self.branches = ["All Branches"]
        self.build_login_screen()

    def build_login_screen(self):
        self.clear_screen()
        self.root.geometry("300x300")
        self.root.resizable(False, False)
        self.root.configure(bg=APP_BG_COLOR)

        frame = tk.Frame(self.root, bg=APP_BG_COLOR)
        frame.pack(expand=True)
        # Apply custom style for the login button
        style = ttk.Style()
        style.configure("Accent.TButton", background=BTN_COLOR, foreground=BTN_TEXT_COLOR, font=FONT_NORMAL, borderwidth=0)
        style.map("Accent.TButton", background=[('active', BTN_COLOR)], foreground=[('active', BTN_TEXT_COLOR)])

        tk.Label(frame, text="Login", font=FONT_TITLE, bg=APP_BG_COLOR).pack(pady=20)

        tk.Label(frame, text="Username", font=FONT_NORMAL, bg=APP_BG_COLOR).pack()
        self.username_entry = ttk.Entry(frame, font=FONT_NORMAL) # Changed to ttk.Entry
        self.username_entry.pack(pady=5)

        tk.Label(frame, text="Password", font=FONT_NORMAL, bg=APP_BG_COLOR).pack()
        self.password_entry = ttk.Entry(frame, show='*', font=FONT_NORMAL) # Changed to ttk.Entry
        self.password_entry.pack(pady=5)

        ttk.Button(frame, text="Login", command=self.authenticate, style="Accent.TButton").pack(pady=20, ipadx=10, ipady=5)
        


    def authenticate(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        if USERS.get(username) == password:
            self.build_main_screen()
            messagebox.showinfo("Login Success", "Welcome ! " + username)
        else:
            messagebox.showerror("Login Failed", "Invalid username or password")

    def build_main_screen(self):
        self.clear_screen()
        # ----- Center the window -----
        width, height = 1280, 720
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.configure(bg=APP_BG2_COLOR)

        # Configure ttk styles
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TButton", font=FONT_NORMAL, padding=6, background=BTN_COLOR, foreground=BTN_TEXT_COLOR, borderwidth=0)
        style.map("TButton", background=[('active', BTN_COLOR)], foreground=[('active', BTN_TEXT_COLOR)]) # Keep active state consistent

        style.configure("TCombobox", font=FONT_NORMAL, padding=3)
        style.configure("TLabel", background=APP_BG2_COLOR, foreground="white", font=FONT_NORMAL) # Labels in the main screen
        style.configure("TFrame", background=APP_BG2_COLOR)
        style.configure("TLabelframe", background=APP_BG2_COLOR, foreground="white")
        style.configure("TLabelframe.Label", background=APP_BG2_COLOR, foreground="white", font=FONT_BOLD)

        # Main PanedWindow for resizable sections
        self.main_pane = ttk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        self.main_pane.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Left Control Frame
        control_frame = ttk.Frame(self.main_pane, padding="10 10 10 10", relief="groove", borderwidth=2)
        self.main_pane.add(control_frame, weight=1) # Give control frame some initial weight

        # Data Operations LabelFrame
        data_ops_frame = ttk.LabelFrame(control_frame, text="Data Operations", padding="10")
        data_ops_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Button(data_ops_frame, text="Load Data File", command=self.load_csv).pack(fill='x', pady=5)

        # Summary Text Area
        summary_frame = ttk.LabelFrame(control_frame, text="Data Summary", padding="10")
        summary_frame.grid(row=1, column=0, sticky="nsew", pady=(0, 10))
        self.summary = tk.Text(summary_frame, height=15, width=40, font=FONT_NORMAL, bg="#e0e0e0", fg="#333333", relief="flat")
        self.summary.pack(expand=True, fill='both')


        # Analysis Options LabelFrame
        analysis_options_frame = ttk.LabelFrame(control_frame, text="Analysis Options", padding="10")
        analysis_options_frame.grid(row=2, column=0, sticky="ew", pady=(0, 10))

        ttk.Label(analysis_options_frame, text="Select Analysis Type:").pack(fill='x', pady=(0,5))
        self.combo = ttk.Combobox(analysis_options_frame, values=[
            "Monthly Branch Sales",
            "Price Analysis",
            "Weekly Sales",
            "Product Preference",
            "Sales Distribution"
        ], state="readonly") # Make combobox read-only
        self.combo.set("Monthly Branch Sales") # Default selection
        self.combo.pack(fill='x', pady=5)

        ttk.Label(analysis_options_frame, text="Filter by Branch:").pack(fill='x', pady=(5,0))
        self.branch_combo = ttk.Combobox(analysis_options_frame, values=self.branches, state="readonly")
        self.branch_combo.set("All Branches")
        self.branch_combo.pack(fill='x', pady=5)

        ttk.Button(analysis_options_frame, text="Run Analysis", command=self.run_analysis).pack(fill='x', pady=10)


        # Report & Export LabelFrame
        report_export_frame = ttk.LabelFrame(control_frame, text="Report & Export", padding="10")
        report_export_frame.grid(row=3, column=0, sticky="ew")
        ttk.Button(report_export_frame, text="Export Analysis as PDF", command=self.export_pdf).pack(fill='x', pady=5)
        ttk.Button(report_export_frame, text="Export Analysis as CSV", command=self.export_csv).pack(fill='x', pady=5)
        ttk.Button(report_export_frame, text="Generate Comprehensive Report (PDF)", command=self.generate_report).pack(fill='x', pady=5)

        # Configure control_frame column to expand
        control_frame.grid_rowconfigure(1, weight=1) # Allow summary frame to expand
        control_frame.grid_columnconfigure(0, weight=1)

        # Right Display Frame
        display_frame = ttk.Frame(self.main_pane, padding="10 10 10 10", relief="groove", borderwidth=2)
        self.main_pane.add(display_frame, weight=3) # Give display frame more initial weight

        # Analysis Output Text Area
        output_frame = ttk.LabelFrame(display_frame, text="Analysis Results", padding="10")
        output_frame.pack(fill='x', pady=(0, 10))
        self.output = tk.Text(output_frame, height=15, font=FONT_NORMAL, bg="#e0e0e0", fg="#333333", relief="flat")
        self.output.pack(expand=True, fill='both')

        # Chart Area
        self.chart_area_frame = ttk.LabelFrame(display_frame, text="Visual Representation", padding="10")
        self.chart_area_frame.pack(fill='both', expand=True, pady=(0,10))
        self.chart_area = tk.Frame(self.chart_area_frame, bg="white") # Background for chart
        self.chart_area.pack(fill='both', expand=True)

    def load_csv(self):
        filepath = filedialog.askopenfilename(filetypes=[("CSV Files", "*.csv")])
        if filepath:
            self.sales = load_sales_from_csv(filepath)
            self.branches = ["All Branches"] + sorted(set(s.branch for s in self.sales))
            self.branch_combo['values'] = self.branches

            # Count records per branch
            branch_counts = defaultdict(int)
            for s in self.sales:
                branch_counts[s.branch] += 1

            # Prepare summary text
            summary_lines = [
                f"DATA SUMMARY\n====================",
                f"Total Records: {len(self.sales)}",
                f"Branches Found: {len(branch_counts)}"
            ]
            for branch, count in branch_counts.items():
                summary_lines.append(f"  {branch}: {count} records")

            self.summary.delete("1.0", tk.END)
            self.summary.insert(tk.END, "\n".join(summary_lines))

            messagebox.showinfo("Data Loaded", f"{len(self.sales)} records loaded from file.")


    def run_analysis(self):
        selection = self.combo.get()
        filter_branch = self.branch_combo.get()
        strategy_map = {
            "Monthly Branch Sales": MonthlyBranchSalesAnalysis(),
            "Price Analysis": PriceAnalysis(),
            "Weekly Sales": WeeklySalesAnalysis(),
            "Product Preference": ProductPreferenceAnalysis(),
            "Sales Distribution": SalesDistributionAnalysis(),
        }
        if selection in strategy_map:
            self.analyzer.set_strategy(strategy_map[selection])
            result = self.analyzer.analyze(self.sales, filter_branch)
            chart_data = self.analyzer.get_chart_data(self.sales, filter_branch)

            self.output.delete("1.0", tk.END)
            self.output.insert(tk.END, result)
            self.plot_chart(chart_data, selection)
        else:
            messagebox.showerror("Error", "Please select a valid analysis type")

    def plot_chart(self, data: Dict, title: str):
        for widget in self.chart_area.winfo_children():
            widget.destroy()

        if not data:
            return

        fig, ax = plt.subplots(figsize=(7, 4))
        keys = list(data.keys())
        values = list(data.values())

        if title == "Sales Distribution":
            colors = plt.cm.Set3(np.linspace(0, 1, len(keys)))
            ax.pie(values, labels=keys, autopct='%1.1f%%', startangle=140, colors=colors)
            ax.set_title("Sales Distribution (Transaction Ranges)", fontsize=14)

        elif title == "Monthly Branch Sales":
            df = pd.DataFrame({'key': keys, 'value': values})
            df[['Branch', 'Month']] = df['key'].str.split('-', n=1, expand=True)
            pivot = df.pivot(index='Month', columns='Branch', values='value')
            pivot.plot(kind='bar', ax=ax, colormap='Accent')
            ax.set_title("Monthly Sales by Branch", fontsize=14)
            ax.set_ylabel("Total Sales (LKR)")
            ax.set_xlabel("Month")

        elif title == "Price Analysis":
            ax.barh(keys, values, color=plt.cm.Blues(np.linspace(0.4, 0.9, len(keys))))
            ax.set_title("Average Price per Product", fontsize=14)
            ax.set_xlabel("Price (LKR)")
            ax.invert_yaxis()

        elif title == "Weekly Sales":
            ax.plot(keys, values, marker='o', linestyle='-', color='tab:green')
            ax.set_title("Weekly Sales Trend", fontsize=14)
            ax.set_ylabel("Sales (LKR)")
            ax.set_xticks(range(len(keys)))
            ax.set_xticklabels(keys, rotation=45, ha='right')

        elif title == "Product Preference":
            sorted_items = sorted(data.items(), key=lambda x: x[1], reverse=True)
            sorted_keys, sorted_values = zip(*sorted_items)
            colors = plt.cm.Oranges(np.linspace(0.5, 0.9, len(sorted_keys)))
            ax.bar(sorted_keys, sorted_values, color=colors)
            ax.set_title("Product Preference (Most Sold)", fontsize=14)
            ax.set_ylabel("Quantity Sold")
            ax.set_xticks(range(len(sorted_keys)))
            ax.set_xticklabels(sorted_keys, rotation=45, ha='right')

        ax.grid(True, linestyle='--', alpha=0.5)
        fig.tight_layout()

        canvas = FigureCanvasTkAgg(fig, master=self.chart_area)
        canvas.draw()
        canvas.get_tk_widget().pack(fill='both', expand=True)

    def export_pdf(self):
        text = self.output.get("1.0", tk.END).strip()
        if not text:
            messagebox.showerror("Error", "No analysis result to export.")
            return

        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if filepath:
            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=10)
            for line in text.split('\n'):
                pdf.cell(200, 10, txt=line, ln=True)
            pdf.output(filepath)
            messagebox.showinfo("Exported", "Analysis exported to PDF successfully.")

    def export_csv(self):
        text = self.output.get("1.0", tk.END).strip()
        if not text:
            messagebox.showerror("Error", "No analysis result to export.")
            return

        filepath = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files", "*.csv")])
        if filepath:
            with open(filepath, 'w', newline='') as f:
                writer = csv.writer(f)
                for line in text.split('\n'):
                    writer.writerow([line])
            messagebox.showinfo("Exported", "Analysis exported to CSV successfully.")

    def generate_report(self):
        analysis_text = self.output.get("1.0", tk.END).strip()
        if not analysis_text:
            messagebox.showerror("Error", "No analysis result to include in report.")
            return

        filepath = filedialog.asksaveasfilename(defaultextension=".pdf", filetypes=[("PDF files", "*.pdf")])
        if not filepath:
            return

        try:
            with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmpfile:
                chart_path = tmpfile.name
                fig = plt.gcf()
                fig.savefig(chart_path)

            pdf = FPDF()
            pdf.add_page()
            pdf.set_font("Arial", size=12)
            pdf.cell(200, 10, txt="Sales Analysis Report", ln=True, align='C')
            pdf.ln(10)

            pdf.set_font("Arial", size=10)
            for line in analysis_text.split('\n'):
                pdf.multi_cell(0, 8, txt=line)

            pdf.ln(5)
            pdf.image(chart_path, x=10, w=180)
            pdf.output(filepath)
            os.remove(chart_path)

            messagebox.showinfo("Report Generated", "Sales analysis report saved successfully.")
        except Exception as e:
            messagebox.showerror("Error", f"Failed to generate report.\n{e}")

    def clear_screen(self):
        for widget in self.root.winfo_children():
            widget.destroy()

# ----- Main Execution -----
if __name__ == '__main__':
    root = tk.Tk()
    app = SalesApp(root)
    root.mainloop()