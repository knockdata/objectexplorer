# ObjectExplorer from Python: a workbook's sheet and a CSV inside a zip read as tables and joined, a Word
# document parsed and rendered as a page, a drawing rendered as a picture. Run it with ./run.sh.
import json
import pathlib

import objectexplorer as oe

here = pathlib.Path(__file__).parent
data = here / "data"
out = here / "out"
out.mkdir(exist_ok=True)

customers = oe.read(f"{data}/customers.xlsx!/Customers")
orders = oe.read(f"{data}/orders-2026.zip!/q4/orders.csv")
print(customers.to_pandas(), "\n")
print(oe.schema(f"{data}/orders-2026.zip!/q4/orders.csv"), "\n")

totals = orders.group_by("customer_id").aggregate([("amount", "sum"), ("order_id", "count")])
joined = totals.join(customers, "customer_id", "id").sort_by([("amount_sum", "descending")])
print(joined.select(["name", "order_id_count", "amount_sum"]).to_pandas(), "\n")

document = oe.parse(data / "report.docx")
print(document["format"], document["reader"], json.dumps(document["document"])[:200], "…\n")

(out / "report.html").write_text(oe.render(data / "report.docx", "html"))
(out / "floor.png").write_bytes(oe.render(data / "floor.svg", "png", size=800))
print("written:", out / "report.html", out / "floor.png")
