# Makes the example's sample files in data/:
#   uv run --no-project --with openpyxl python3 make_data.py
import io
import zipfile

import openpyxl

customers = [("id", "name", "city"), (1, "Alva", "Stockholm"), (2, "Bo", "Oslo"), (3, "Cleo", "Copenhagen")]
workbook = openpyxl.Workbook()
sheet = workbook.active
sheet.title = "Customers"
for row in customers:
	sheet.append(row)
workbook.save("data/customers.xlsx")

orders = io.StringIO()
orders.write("order_id,customer_id,amount\n")
for order_id, customer_id, amount in [(101, 1, 250.5), (102, 2, 99.0), (103, 1, 12.25), (104, 3, 480.0), (105, 2, 33.75)]:
	orders.write(f"{order_id},{customer_id},{amount}\n")
with zipfile.ZipFile("data/orders-2026.zip", "w", zipfile.ZIP_DEFLATED) as archive:
	archive.writestr("q4/orders.csv", orders.getvalue())
