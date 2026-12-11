"""One-off cleaning script. Needs openpyxl."""
import sys

import pandas as pd

raw = pd.read_excel(sys.argv[1], dtype={"InvoiceNo": str, "StockCode": str})
print("raw", raw.shape)

# 1. Remove exact duplicate rows
d = raw.drop_duplicates()
print("duplicates removed", len(raw) - len(d))

# 2. Keep real products only (their codes start with 5 digits)
n = len(d)
d = d[d.StockCode.str.match(r"^\d{5}")]
print("non-product removed", n - len(d))

# 3. Remove lines with no price or no description
n = len(d)
d = d[(d.UnitPrice > 0) & d.Description.notna()]
print("zero price removed", n - len(d))

# 4. Negative quantities are only valid for cancellations (invoice starts with C)
d = d[(d.Quantity > 0) | d.InvoiceNo.str.startswith("C")]

# 5. Add the columns the dashboard needs
d = d.assign(
    CustomerType=d.CustomerID.notna().map({True: "Registered", False: "Guest"}),
    Revenue=(d.Quantity * d.UnitPrice).round(2),
    CustomerID=d.CustomerID.astype("Int64"),
    Description=d.Description.str.strip(),
)

# 6. Use one name for each product code
d["Description"] = d.groupby("StockCode").Description.transform(lambda s: s.mode().iat[0])

d.to_csv(sys.argv[2], index=False, compression="gzip")
print("clean", d.shape)
