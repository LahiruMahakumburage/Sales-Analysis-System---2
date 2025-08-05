import pytest
import sys
import os
import csv
import tempfile
from unittest import mock
from io import StringIO

# Allow imports from parent directory
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import (
    Sale, load_sales_from_csv,
    MonthlyBranchSalesAnalysis, PriceAnalysis,
    WeeklySalesAnalysis, ProductPreferenceAnalysis,
    SalesDistributionAnalysis,
    SalesApp
)

# ----- Fixtures -----
@pytest.fixture
def sample_sales():
    return [
        Sale("Colombo", "Milk", "2025-06-01", 10, 100),
        Sale("Kandy", "Bread", "2025-06-02", 20, 50),
        Sale("Matara", "Milk", "2025-06-03", 5, 120),
        Sale("Kandy", "Sugar", "2025-06-01", 15, 80),
    ]

# ----- Strategy Pattern Tests (Parameterized) -----
@pytest.mark.parametrize("strategy_class, expected_keyword", [
    (MonthlyBranchSalesAnalysis, "Total Sales"),
    (PriceAnalysis, "Avg Price"),
    (WeeklySalesAnalysis, "Week"),
    (ProductPreferenceAnalysis, "sold"),
    (SalesDistributionAnalysis, "transactions"),
])
def test_strategy_outputs(sample_sales, strategy_class, expected_keyword):
    strategy = strategy_class()
    result = strategy.analyze(sample_sales)
    assert expected_keyword in result

# ----- Individual Strategy Tests -----
def test_monthly_branch_sales_analysis(sample_sales):
    strategy = MonthlyBranchSalesAnalysis()
    result = strategy.analyze(sample_sales)
    assert "Colombo" in result
    assert "Kandy" in result
    assert "Total Sales" in result

def test_price_analysis(sample_sales):
    strategy = PriceAnalysis()
    result = strategy.analyze(sample_sales)
    assert "Product: Milk, Avg Price: 110.00" in result
    assert "Product: Bread, Avg Price: 50.00" in result
    assert "Product: Sugar, Avg Price: 80.00" in result

def test_weekly_sales_analysis(sample_sales):
    strategy = WeeklySalesAnalysis()
    result = strategy.analyze(sample_sales)
    assert "Week" in result

def test_product_preference_analysis(sample_sales):
    strategy = ProductPreferenceAnalysis()
    result = strategy.analyze(sample_sales)
    assert "sold" in result

def test_sales_distribution_analysis(sample_sales):
    strategy = SalesDistributionAnalysis()
    result = strategy.analyze(sample_sales)
    assert "transactions" in result

# ----- Test for load_sales_from_csv -----
def test_load_sales_from_csv():
    # Create a temporary CSV file with sample data
    csv_content = """Branch,Product,Date,Quantity,Price
Colombo,Milk,2025-06-01,10,100
Kandy,Bread,2025-06-02,20,50
Matara,Milk,2025-06-03,5,120
Kandy,Sugar,2025-06-01,15,80
"""
    with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.csv') as temp_csv:
        temp_csv.write(csv_content)
        temp_csv.flush()
        temp_csv_path = temp_csv.name

    # Call load function
    sales = load_sales_from_csv(temp_csv_path)

    # Clean up file
    os.unlink(temp_csv_path)

    # Assertions
    assert len(sales) == 4
    assert all(isinstance(sale, Sale) for sale in sales)
    assert sales[0].branch == "Colombo"
    assert sales[0].product == "Milk"
    assert sales[0].quantity == 10
    assert abs(sales[0].price - 100) < 1e-5

# ----- Helper Mock for SalesApp output Text widget -----
class DummyTextWidget:
    def __init__(self, text):
        self._text = text

    def get(self, start, end):
        return self._text

# ----- Test export_pdf -----
def test_export_pdf(tmp_path):
    # Setup SalesApp instance with dummy output text widget
    app = SalesApp.__new__(SalesApp)  # Bypass __init__
    dummy_text = "Line1\nLine2\nLine3"
    app.output = DummyTextWidget(dummy_text)

    # Patch filedialog to return a file path in tmp_path
    filepath = tmp_path / "test_export.pdf"

    with mock.patch('tkinter.filedialog.asksaveasfilename', return_value=str(filepath)):
        with mock.patch('tkinter.messagebox.showinfo') as mock_info:
            app.export_pdf()
            mock_info.assert_called_once()
    
    # Check the file is created and contains some data
    assert filepath.exists()
    assert filepath.stat().st_size > 0

# ----- Test export_csv -----
def test_export_csv(tmp_path):
    app = SalesApp.__new__(SalesApp)
    dummy_text = "Line1\nLine2\nLine3"
    app.output = DummyTextWidget(dummy_text)

    filepath = tmp_path / "test_export.csv"

    with mock.patch('tkinter.filedialog.asksaveasfilename', return_value=str(filepath)):
        with mock.patch('tkinter.messagebox.showinfo') as mock_info:
            app.export_csv()
            mock_info.assert_called_once()

    assert filepath.exists()
    with open(filepath, 'r') as f:
        lines = f.read().splitlines()
    assert lines == ["Line1", "Line2", "Line3"]
