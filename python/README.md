# ObjectExplorer for Python

Read, parse and render any file [ObjectExplorer](https://objectexplorer.com) opens, from Python, with no window: a sheet of a workbook, a CSV inside a zip on S3, an SPSS survey, a Word document, a drawing.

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

## The API

| Call                                          | Gives                                                                                                  |
|-----------------------------------------------|--------------------------------------------------------------------------------------------------------|
| `oe.read(uri, columns=None)`                  | a table as a `pyarrow.Table`; `columns` keeps those, in that order, each with an optional type (`"amount:double"`) |
| `oe.schema(uri)`                              | `{"columns": [{"name", "type"}], "parts": [...]}`, the rows not read                                    |
| `oe.parse(path)`                              | `{"path", "format", "reader", "document"}`: what the reader makes of the file, as plain data           |
| `oe.render(path, format="html", size=None)`   | `html`, `md` or `text` as a `str`; `png` as `bytes` (`size`: pixels on the longer side, 1200)           |
| `oe.version()`                                | the program's version                                                                                  |

A failure raises `oe.Error`, its `code` the error's name (`E_FORMAT_UNKNOWN`, `E_QUERY_NAME` …); a file that is not there raises `oe.FileNotFound`, which is also a `FileNotFoundError`.

### What a uri is

- A path on this disk (`~` and relative paths too), or an object in a bucket: `s3://`, `gs://`, `az://`, `abfss://container@account.dfs.core.windows.net/path`.
- `!/` reaches inside: `orders.zip!/q4/orders.csv` (a file in an archive), `book.xlsx!/Customers` (a sheet), `shop.sqlite!/orders` (a database's table).
- For `read` and `schema`, a glob (`s3://sales/2026/*.parquet`) or a folder is several parts read as one table.

Buckets are reached with this machine's own sign-ins: the AWS profile and environment, Google's application default credentials, Azure's CLI sign-in. To give them by hand, or to keep downloaded objects in a folder of your own, make a session:

```python
session = oe.Session(settings={"s3.profile": "work", "s3.region": "eu-north-1"}, cache="/data/objectexplorer-cache")
table = session.read("s3://sales/2026/*.parquet")
```

The settings are those of `objectexplorer read --set`: `s3.profile`, `s3.region`, `s3.endpoint`, `s3.access_key_id`, `s3.secret_access_key`, `s3.session_token`, `gcs.key_file`, `azure.account_key`, `azure.sas`, `azure.tenant_id`, `azure.client_id`, `azure.client_secret`.

### What render gives

| Format | For                                                                                         |
|--------|---------------------------------------------------------------------------------------------|
| `html` | a document, a book, a notebook, a PDF's text as a page; a table's first 200 rows; text; an archive's entries; a picture as a page holding it |
| `png`  | an image, a drawing's shapes drawn, a CAD solid                                             |
| `md`   | a document or a table as Markdown                                                           |
| `text` | a document's text, or text                                                                  |

## How it works

The package is pure Python. The reading is done by the ObjectExplorer program, started on the first call and kept running beside Python for as long as it runs: each call is a request on its input and an answer on its output, a table as an Arrow stream, so a call costs no new process. A file that makes a reader fail ends that program, not Python; the next call starts it again.

The program is found in this order:

1. `OBJECTEXPLORER_PROGRAM`, the path of a program.
2. `objectexplorer` on `PATH` (the app's installer and `brew install objectexplorer` put it there).
3. The Mac app: `/Applications/ObjectExplorer.app`, then `~/Applications/ObjectExplorer.app`.
4. On Linux (x64 and arm64), the latest release, or the one `OBJECTEXPLORER_VERSION` names, downloaded once into `~/.cache/objectexplorer/<version>/`.

On macOS and Windows without the app, [install it](https://objectexplorer.com/download) first.

The same `import objectexplorer` works in a Python cell of ObjectExplorer's notebook, with the notebook's own calls besides (`oe.path`, `oe.query` …).

## Example

[examples/](https://github.com/knockdata/objectexplorer/tree/main/python/examples) reads a workbook's sheet and a CSV inside a zip and joins them, parses a Word document and renders it as a page, and renders a drawing as a picture. With [uv](https://docs.astral.sh/uv/) installed, from any folder:

```sh
python/examples/run.sh
```

## Documentation

[objectexplorer.com/analyze/python-package](https://objectexplorer.com/analyze/python-package)
