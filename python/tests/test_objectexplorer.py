# The package against an objectexplorer program (OBJECTEXPLORER_PROGRAM, else found as the module finds it),
# on the example's files:
#   python3 -m unittest discover -s python/tests
import os
import pathlib
import unittest

import objectexplorer as oe

DATA = pathlib.Path(__file__).resolve().parent.parent / "examples" / "data"


class ObjectExplorerTest(unittest.TestCase):
	def test_read_a_sheet_and_a_csv_in_a_zip(self):
		customers = oe.read(DATA / "customers.xlsx!/Customers")
		self.assertEqual(customers.column_names, ["id", "name", "city"])
		self.assertEqual(customers.column("name").to_pylist(), ["Alva", "Bo", "Cleo"])
		orders = oe.read(f"{DATA}/orders-2026.zip!/q4/orders.csv", columns=["amount", "order_id:string"])
		self.assertEqual(orders.column_names, ["amount", "order_id"])
		self.assertEqual(orders.column("order_id").to_pylist()[0], "101")
		self.assertEqual(sum(orders.column("amount").to_pylist()), 875.5)

	def test_schema(self):
		found = oe.schema(f"{DATA}/orders-2026.zip!/q4/orders.csv")
		self.assertEqual(found["columns"], [{"name": "order_id", "type": "long"}, {"name": "customer_id", "type": "long"}, {"name": "amount", "type": "double"}])

	def test_parse_a_document(self):
		found = oe.parse(DATA / "report.docx")
		self.assertEqual((found["format"], found["reader"]), ("docx", "docx"))
		self.assertEqual(found["document"]["blocks"][0]["runs"][0]["text"], "Fourth quarter")

	def test_render_html_png_md_text(self):
		self.assertIn("<h1>Fourth quarter</h1>", oe.render(DATA / "report.docx"))
		self.assertTrue(oe.render(DATA / "report.docx", "md").startswith("# Fourth quarter"))
		self.assertTrue(oe.render(DATA / "report.docx", "text").startswith("Fourth quarter"))
		picture = oe.render(DATA / "floor.svg", "png", size=400)
		self.assertEqual(picture[:8], b"\x89PNG\r\n\x1a\n")
		self.assertIn("<th>order_id</th>", oe.render(f"{DATA}/orders-2026.zip!/q4/orders.csv"))

	def test_errors_and_the_session_goes_on(self):
		with self.assertRaises(FileNotFoundError) as caught:
			oe.read(DATA / "none.csv")
		self.assertEqual(caught.exception.code, "E_FILE_NOT_FOUND")
		with self.assertRaises(oe.Error) as caught:
			oe.read(DATA / "customers.xlsx!/Nope")
		self.assertEqual(caught.exception.code, "E_QUERY_NAME")
		with self.assertRaises(ValueError):
			oe.render(DATA / "report.docx", "pdf")
		self.assertEqual(oe.read(DATA / "customers.xlsx!/Customers").num_rows, 3)

	def test_one_program_kept_running_and_started_again_once_it_ended(self):
		session = oe.Session()
		session.version()
		first = session.process.pid
		session.schema(DATA / "customers.xlsx!/Customers")
		self.assertEqual(session.process.pid, first)
		session.process.kill()
		session.process.wait()
		self.assertEqual(session.read(DATA / "customers.xlsx!/Customers").num_rows, 3)
		self.assertNotEqual(session.process.pid, first)
		session.close()
		self.assertIsNone(session.process)

	def test_the_notebook_calls_say_where_they_work(self):
		if os.environ.get("OBJECTEXPLORER_NOTEBOOK") != "1":
			with self.assertRaises(RuntimeError):
				oe.query("select 1")


if __name__ == "__main__":
	unittest.main()
