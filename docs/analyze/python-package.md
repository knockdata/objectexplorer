# Python package

`pip install objectexplorer` reads any file ObjectExplorer opens from your own Python, with no window: a sheet of a workbook, a CSV inside a zip on S3, an SPSS survey, a Word document, a drawing. Tables come back as Arrow, documents as plain data, pages as HTML and pictures as PNG.

## Quick start

```sh
pip install objectexplorer
```

```python
import objectexplorer as oe

table = oe.read("s3://sales/orders-2026.zip!/q4/orders.csv")   # a pyarrow.Table
frame = table.to_pandas()                                       # with pandas installed

document = oe.parse("report.docx")                              # the reader's document, a dict
page = oe.render("report.docx")                                 # an HTML page, a str
picture = oe.render("floor.dxf", "png")                         # a PNG, bytes
```

The package needs the ObjectExplorer program: on a Mac or on Windows, [install the app](/download) first; on Linux it is downloaded by itself on the first call (below).

## The calls

| Call                                          | Gives                                                                                                  |
|-----------------------------------------------|--------------------------------------------------------------------------------------------------------|
| `oe.read(uri, columns=None)`                  | a table as a `pyarrow.Table`; `columns` keeps those, in that order, each with an optional type (`"amount:double"`) |
| `oe.schema(uri)`                              | `{"columns": [{"name", "type"}], "parts": [...]}`, the rows not read                                    |
| `oe.parse(path)`                              | `{"path", "format", "reader", "document"}`: what the reader makes of the file, as plain data           |
| `oe.render(path, format="html", size=None)`   | `html`, `md` or `text` as a `str`; `png` as `bytes` (`size`: pixels on the longer side, 1200)           |
| `oe.version()`                                | the program's version                                                                                  |

A column's type is one of `string`, `long`, `double`, `boolean`, `date`, `timestamp` and `binary`. A failure raises `oe.Error`, its `code` the error's name (`E_FORMAT_UNKNOWN`, `E_QUERY_NAME` …); a file that is not there raises `oe.FileNotFound`, which is also a `FileNotFoundError`.

## What a uri is

- A path on this disk (`~` and relative paths too), or an object in a bucket: `s3://`, `gs://`, `az://`, `abfss://container@account.dfs.core.windows.net/path`.
- `!/` reaches inside: `orders.zip!/q4/orders.csv` (a file in an archive), `book.xlsx!/Customers` (a sheet), `shop.sqlite!/orders` (a database's table).
- For `read` and `schema`, a glob (`s3://sales/2026/*.parquet`) or a folder is several parts read as one table.

Buckets are reached with the machine's own sign-ins, as in [Apache Spark](/analyze/spark): the AWS profile and environment, Google's application default credentials, Azure's CLI sign-in. To give them by hand, or to keep downloaded objects in a folder of your own, make a session:

```python
session = oe.Session(settings={"s3.profile": "work", "s3.region": "eu-north-1"}, cache="/data/objectexplorer-cache")
table = session.read("s3://sales/2026/*.parquet")
```

## What render gives

| Format | For                                                                                         |
|--------|---------------------------------------------------------------------------------------------|
| `html` | a document, a book, a notebook, a PDF's text as a page; a table's first 200 rows; text; an archive's entries; a picture as a page holding it |
| `png`  | an image, a drawing's shapes drawn, a CAD solid                                             |
| `md`   | a document or a table as Markdown                                                           |
| `text` | a document's text, or text                                                                  |

Nothing needs a browser: the page and the picture are made by ObjectExplorer's own readers.

## How it works

The package is pure Python. The reading is done by the ObjectExplorer program, started on the first call and kept running beside Python for as long as it runs: each call is a request to it and an answer back, a table as an Arrow stream, so a call starts no new process. A hundred small reads take about half a second this way, against seven and a half seconds starting the program for each. A file that makes a reader fail ends the program, not Python; the next call starts it again.

The program is found in this order:

1. `OBJECTEXPLORER_PROGRAM`, the path of a program.
2. `objectexplorer` on `PATH`.
3. The Mac app: `/Applications/ObjectExplorer.app`, then `~/Applications/ObjectExplorer.app`.
4. On Linux (x64 and arm64), the latest release, or the one `OBJECTEXPLORER_VERSION` names, downloaded once into `~/.cache/objectexplorer/<version>/`.

The same program answers on the command line:

```sh
objectexplorer read 'book.xlsx!/Customers'                 # CSV; --format json or arrow
objectexplorer parse report.docx --json
objectexplorer render floor.dxf floor.png --format png
```

## In the notebook

A [Python cell](/analyze/python) of the notebook has the same `objectexplorer` already imported, with the notebook's own calls besides: `objectexplorer.path`, `objectexplorer.query` and the others.

## Example

[python/examples](https://github.com/knockdata/objectexplorer/tree/main/python/examples) reads a workbook's sheet and a CSV inside a zip and joins them, parses a Word document and renders it as a page, and renders a drawing as a picture. With [uv](https://docs.astral.sh/uv/) installed, from any folder:

```sh
python/examples/run.sh
```

```
   name  order_id_count  amount_sum
0  Cleo               1      480.00
1  Alva               2      262.75
2    Bo               2      132.75
```
