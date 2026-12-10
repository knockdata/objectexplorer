# Makes the example's sample files in data/:
#   uv run --no-project --with openpyxl --with python-docx python3 make_data.py
import io
import zipfile

import docx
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

report = docx.Document()
report.add_heading("Fourth quarter", level=1)
report.add_paragraph("Orders grew in every city. Cleo placed the largest single order.")
report.add_heading("Next", level=2)
report.add_paragraph("Open a shop in Helsinki.")
report.save("data/report.docx")

floor = """<svg xmlns="http://www.w3.org/2000/svg" width="400" height="260" viewBox="0 0 400 260">
	<rect x="10" y="10" width="380" height="240" fill="#f4f1ea" stroke="#333" stroke-width="4"/>
	<line x1="200" y1="10" x2="200" y2="170" stroke="#333" stroke-width="4"/>
	<line x1="10" y1="140" x2="140" y2="140" stroke="#333" stroke-width="4"/>
	<text x="80" y="80" font-family="sans-serif" font-size="20">Shop</text>
	<text x="270" y="80" font-family="sans-serif" font-size="20">Store</text>
</svg>
"""
with open("data/floor.svg", "w") as file:
	file.write(floor)
