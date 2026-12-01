# Power BI dashboard guide

## Import
1. Run the data preparation scripts in the main README.
2. Open Power BI Desktop → Get Data → Text/CSV.
3. Import `data/processed/transactions.csv`, `monthly_sales.csv`,
   `product_performance.csv`, `country_performance.csv`, and `customer_segments.csv`.
4. Set `InvoiceDate` to Date/Time, `Revenue` and `UnitPrice` to Decimal Number,
   `Quantity` to Whole Number, and IDs to Text.
5. Create a one-to-many relationship from customer segments' `CustomerID` to
   transactions' `CustomerID` if you want customer-level filtering. Avoid creating
   ambiguous relationships between aggregated summary tables.

## Suggested DAX measures
```DAX
Total Revenue = SUM(transactions[Revenue])

Total Orders = DISTINCTCOUNT(transactions[InvoiceNo])

Unique Customers = DISTINCTCOUNT(transactions[CustomerID])

Units Sold = SUM(transactions[Quantity])

Average Order Value = DIVIDE([Total Revenue], [Total Orders])

Revenue per Customer = DIVIDE([Total Revenue], [Unique Customers])
```

## Page 1 — Executive Sales Overview
- KPI cards: Total Revenue, Total Orders, Unique Customers, Average Order Value
- Line chart: Revenue by month
- Bar chart: Revenue by country
- Slicers: InvoiceDate, Country

## Page 2 — Product Performance
- Top 10 products by revenue
- Units sold by product
- Revenue contribution by product
- Drill-through to product details

## Page 3 — Customer Intelligence
- Customer segment distribution
- Average spend by segment
- Recency vs Monetary scatter plot
- Customer table with Recency, Frequency, Monetary and Segment

Use a clear title, consistent units, descriptive chart labels and a visible note:
"Revenue is calculated as Quantity × UnitPrice; currency is GBP."
