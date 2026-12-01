
"""Prepare the local Online Retail dataset, clean data, engineer features and build SQLite tables."""

from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import sqlite3

import pandas as pd
import numpy as np

# Project folders
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

RAW.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

REQUIRED = [
    "InvoiceNo", "StockCode", "Description", "Quantity",
    "InvoiceDate", "UnitPrice", "CustomerID", "Country"
]


def load_dataset():

    zip_path = RAW / "online+retail.zip"
    excel_path = RAW / "Online Retail.xlsx"

    # Read the uploaded ZIP file
    if zip_path.exists():

        print("Reading uploaded Online Retail ZIP file...")

        with ZipFile(zip_path, "r") as archive:

            excel_files = [
                name for name in archive.namelist()
                if name.lower().endswith((".xlsx", ".xls"))
            ]

            if not excel_files:
                raise FileNotFoundError(
                    "No Excel file found inside the ZIP."
                )

            with archive.open(excel_files[0]) as file:
                df = pd.read_excel(BytesIO(file.read()))

    # Alternatively read an extracted Excel file
    elif excel_path.exists():

        print("Reading Online Retail Excel file...")

        df = pd.read_excel(excel_path)

    else:

        raise FileNotFoundError(
            "Dataset not found! Place online+retail.zip "
            "inside data/raw folder."
        )

    return df


def main():

    print("\nLoading Online Retail Dataset...")

    df = load_dataset()

    # Standardize column names
    df.columns = [
        str(col).strip().replace(" ", "")
        for col in df.columns
    ]

    print("\nAvailable Columns:")
    print(df.columns.tolist())

    # Validate required columns
    missing = [
        col for col in REQUIRED
        if col not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns: {missing}"
        )

    print("\nDataset loaded successfully!")
    print("Original rows:", len(df))

    # Convert data types
    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"], errors="coerce"
    )

    df["Quantity"] = pd.to_numeric(
        df["Quantity"], errors="coerce"
    )

    df["UnitPrice"] = pd.to_numeric(
        df["UnitPrice"], errors="coerce"
    )

    df["CustomerID"] = pd.to_numeric(
        df["CustomerID"], errors="coerce"
    )

    # Handle missing values in essential fields
    df = df.dropna(
        subset=[
            "InvoiceNo",
            "StockCode",
            "InvoiceDate",
            "Quantity",
            "UnitPrice",
            "CustomerID"
        ]
    )

    # Convert identifiers to strings
    df["InvoiceNo"] = df["InvoiceNo"].astype(str)
    df["StockCode"] = df["StockCode"].astype(str)
    df["CustomerID"] = (
        df["CustomerID"].astype("int64").astype(str)
    )

    # Handle descriptive columns
    df["Description"] = (
        df["Description"]
        .fillna("Unknown product")
        .astype(str)
        .str.strip()
    )

    df["Country"] = (
        df["Country"]
        .fillna("Unknown")
        .astype(str)
        .str.strip()
    )

    # Remove cancelled invoices
    df = df[
        ~df["InvoiceNo"].str.upper().str.startswith("C")
    ]

    # Remove returns and invalid prices for sales analysis
    df = df[
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ].copy()

    # Remove duplicate records
    df = df.drop_duplicates()

    # Calculate revenue
    df["Revenue"] = (
        df["Quantity"] * df["UnitPrice"]
    )

    # Sort transactions by date
    df = df.sort_values("InvoiceDate")

    # Create monthly column
    df["InvoiceMonth"] = (
        df["InvoiceDate"]
        .dt.to_period("M")
        .astype(str)
    )

    print("\nData cleaning completed!")
    print("Clean rows:", len(df))

    # ---------------------------------
    # MONTHLY SALES ANALYSIS
    # ---------------------------------

    monthly = (
        df.groupby("InvoiceMonth", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique"),
            UnitsSold=("Quantity", "sum")
        )
    )

    # ---------------------------------
    # PRODUCT PERFORMANCE
    # ---------------------------------

    products = (
        df.groupby(
            ["StockCode", "Description"],
            as_index=False
        )
        .agg(
            Revenue=("Revenue", "sum"),
            UnitsSold=("Quantity", "sum"),
            Orders=("InvoiceNo", "nunique")
        )
        .sort_values(
            "Revenue",
            ascending=False
        )
    )

    # ---------------------------------
    # COUNTRY PERFORMANCE
    # ---------------------------------

    countries = (
        df.groupby("Country", as_index=False)
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique")
        )
        .sort_values(
            "Revenue",
            ascending=False
        )
    )

    # ---------------------------------
    # CUSTOMER RFM ANALYSIS
    # ---------------------------------

    snapshot = (
        df["InvoiceDate"].max() +
        pd.Timedelta(days=1)
    )

    rfm = (
        df.groupby("CustomerID")
        .agg(
            Recency=(
                "InvoiceDate",
                lambda x: (snapshot - x.max()).days
            ),
            Frequency=(
                "InvoiceNo",
                "nunique"
            ),
            Monetary=(
                "Revenue",
                "sum"
            )
        )
        .reset_index()
    )

    rfm["AvgOrderValue"] = (
        rfm["Monetary"] /
        rfm["Frequency"].replace(0, np.nan)
    )

    rfm["AvgOrderValue"] = (
        rfm["AvgOrderValue"].fillna(0)
    )

    # ---------------------------------
    # EXPORT PROCESSED DATA
    # ---------------------------------

    exports = {
        "transactions.csv": df,
        "monthly_sales.csv": monthly,
        "product_performance.csv": products,
        "country_performance.csv": countries,
        "customer_rfm.csv": rfm
    }

    for filename, data in exports.items():

        data.to_csv(
            OUT / filename,
            index=False
        )

        print(f"Created: {filename}")

    # ---------------------------------
    # CREATE SQLITE DATABASE
    # ---------------------------------

    db_path = OUT / "retail_analytics.db"

    with sqlite3.connect(db_path) as conn:

        for filename, data in exports.items():

            table_name = filename.replace(".csv", "")

            data.to_sql(
                table_name,
                conn,
                if_exists="replace",
                index=False
            )

        conn.execute(
            "CREATE INDEX IF NOT EXISTS "
            "idx_tx_customer ON transactions(CustomerID)"
        )

        conn.execute(
            "CREATE INDEX IF NOT EXISTS "
            "idx_tx_date ON transactions(InvoiceDate)"
        )

        conn.commit()

    # ---------------------------------
    # FINAL SUMMARY
    # ---------------------------------

    print("\n================================")
    print("DATA PREPARATION SUCCESSFUL!")
    print("================================")

    print(f"Clean transactions: {len(df):,}")

    print(
        f"Unique customers: "
        f"{df['CustomerID'].nunique():,}"
    )

    print(
        f"Total revenue: "
        f"£{df['Revenue'].sum():,.2f}"
    )

    print(
        f"Total orders: "
        f"{df['InvoiceNo'].nunique():,}"
    )

    print(f"\nProcessed files saved at: {OUT}")


if __name__ == "__main__":
    main()
