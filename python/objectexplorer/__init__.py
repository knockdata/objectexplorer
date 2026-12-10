"""ObjectExplorer for Python: read, parse and render any file ObjectExplorer opens.

	import objectexplorer as oe

	table = oe.read("s3://sales/orders-2026.zip!/q4/orders.csv")   # a pyarrow.Table
	document = oe.parse("report.docx")                             # the reader's document, a dict
	page = oe.render("report.docx")                                # an HTML page, a str
	picture = oe.render("floor.dxf", "png")                        # a PNG, bytes

The work is done by the objectexplorer program, started on the first call and kept running beside
Python (`objectexplorer session`): one request a line on its stdin, each answer a JSON line and a body
on its stdout. It ends when Python exits, and starts again on the next call if it ended.

The program is found as the Spark jar finds it: OBJECTEXPLORER_PROGRAM, then objectexplorer on PATH,
then the Mac app in /Applications or ~/Applications, else on Linux the latest release (or
OBJECTEXPLORER_VERSION) downloaded once into ~/.cache/objectexplorer/<version>/.

This one file is both the pip package's module and what a python cell of the app's notebook imports
(the app writes it into its python folder, service/python/sessions.js): there its own calls (path,
paths, glob, stat, open, query, frame, uri, current) go back over the cell's session pipes, and read,
parse and render run the app's own program. Standard library only until read() needs pyarrow.
"""

import atexit
import builtins
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import urllib.error
import urllib.request

try:
	from importlib.metadata import version as _package_version

	__version__ = _package_version("objectexplorer")
except Exception:
	__version__ = "0"

__all__ = ["read", "schema", "parse", "render", "version", "program", "Session", "Error", "FileNotFound"]

LATEST = "https://objectexplorer.com/download/linux-x64.tar.gz"
RELEASE = "https://github.com/knockdata/objectexplorer/releases/download/v{version}/objectexplorer-{platform}.tar.gz"
NAMES = ["objectexplorer", "ObjectExplorer"]
MAC_APPLICATIONS = [
	"/Applications/ObjectExplorer.app/Contents/MacOS/ObjectExplorer",
	os.path.expanduser("~/Applications/ObjectExplorer.app/Contents/MacOS/ObjectExplorer"),
]
RENDER_FORMATS = ["html", "png", "md", "text"]


class Error(Exception):
	"""What the program could not do: code is its error code (E_FILE_NOT_FOUND, E_FORMAT_UNKNOWN …)."""

	def __init__(self, line):
		super().__init__(line)
		found = re.match(r"(E_[A-Z_]+)", line)
		self.code = found.group(1) if found else "E_UNCLASSIFIED"


class FileNotFound(Error, FileNotFoundError):
	"""E_FILE_NOT_FOUND: the file, or the file a path reaches inside, is not there."""


def _error_of(line):
	error = Error(line)
	if error.code == "E_FILE_NOT_FOUND":
		error = FileNotFound(line)
	return error


# ---------------------------------------------------------------------------
# finding the program
# ---------------------------------------------------------------------------


def _cache_folder():
	base = os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache")
	return os.path.join(base, "objectexplorer")


def _installed():
	"""objectexplorer on PATH, else the Mac app's program, else None."""
	found = None
	for name in NAMES:
		if found is None:
			found = shutil.which(name)
	for application in MAC_APPLICATIONS:
		if found is None and os.access(application, os.X_OK):
			found = application
	return found


def _latest_version():
	"""The latest release, read from where objectexplorer.com/download/linux-x64.tar.gz redirects to."""

	class NoRedirect(urllib.request.HTTPRedirectHandler):
		def redirect_request(self, request, file, code, message, headers, new_url):
			return None

	opener = urllib.request.build_opener(NoRedirect)
	request = urllib.request.Request(LATEST, method="HEAD")
	location = ""
	try:
		opener.open(request, timeout=20)
	except urllib.error.HTTPError as answer:
		location = answer.headers.get("Location", "")
	found = re.search(r"/download/v([^/]+)/", location)
	if found:
		return found.group(1)
	else:
		raise Error("E_UNCLASSIFIED: could not find the latest ObjectExplorer release at %s; set OBJECTEXPLORER_VERSION or OBJECTEXPLORER_PROGRAM" % LATEST)


def _platform():
	system = platform.system().lower()
	machine = platform.machine().lower()
	if system == "linux" and machine in ("x86_64", "amd64"):
		return "linux-x64"
	elif system == "linux" and machine in ("aarch64", "arm64"):
		return "linux-arm64"
	else:
		raise Error(
			"E_UNCLASSIFIED: ObjectExplorer is downloaded only on Linux x64 and arm64; on %s %s install the app "
			"(https://objectexplorer.com/download) or set OBJECTEXPLORER_PROGRAM to its program" % (platform.system(), machine)
		)


def _download(version, folder):
	"""<folder>/<version>/objectexplorer, downloaded and unpacked the first time: into a folder of its
	own, then renamed in one step, so two processes downloading at once keep one copy."""
	release = os.path.join(folder, version)
	program = os.path.join(release, "objectexplorer")
	if not os.access(program, os.X_OK):
		os.makedirs(folder, exist_ok=True)
		temporary = tempfile.mkdtemp(prefix=version + ".download-", dir=folder)
		archive = os.path.join(temporary, "release.tar.gz")
		url = RELEASE.format(version=version, platform=_platform())
		print("objectexplorer: downloading %s once into %s" % (url, release), file=sys.stderr)
		with urllib.request.urlopen(url, timeout=60) as body, builtins.open(archive, "wb") as file:
			shutil.copyfileobj(body, file)
		with tarfile.open(archive) as packed:
			if hasattr(tarfile, "data_filter"):
				packed.extractall(temporary, filter="data")
			else:
				packed.extractall(temporary)
		os.remove(archive)
		try:
			os.rename(temporary, release)
		except OSError:
			# another process was quicker: its copy stays
			shutil.rmtree(temporary, ignore_errors=True)
	if os.access(program, os.X_OK):
		return program
	else:
		raise Error("E_UNCLASSIFIED: no objectexplorer program in the release at %s" % release)


def program():
	"""The objectexplorer program this module runs, found (or downloaded) as the module's doc says."""
	given = os.environ.get("OBJECTEXPLORER_PROGRAM")
	found = given or _installed()
	if found is None:
		found = _download(os.environ.get("OBJECTEXPLORER_VERSION") or _latest_version(), _cache_folder())
	return found


# ---------------------------------------------------------------------------
# the program kept running
# ---------------------------------------------------------------------------


class Session:
	"""One objectexplorer program kept running, started on the first call. settings are the read
	command's --set values ({"s3.profile": "work"}; else the machine's own sign-ins), cache the folder
	downloaded objects are kept in (else the app's cache)."""

	def __init__(self, program_path=None, cache=None, settings=None):
		self.program_path = program_path
		self.cache = cache
		self.settings = settings or {}
		self.process = None
		self.next_id = 1
		self.lock = threading.Lock()

	def _let_go(self):
		"""The ended program's pipes closed."""
		if self.process is not None:
			for pipe in (self.process.stdin, self.process.stdout):
				try:
					pipe.close()
				except OSError:
					pass
		self.process = None

	def _start(self):
		self._let_go()
		words = [self.program_path or program(), "session"]
		if self.cache is not None:
			words += ["--cache", os.fspath(self.cache)]
		for name, value in self.settings.items():
			words += ["--set", "%s=%s" % (name, value)]
		self.process = subprocess.Popen(words, stdin=subprocess.PIPE, stdout=subprocess.PIPE)

	def _answer_header(self, asked):
		"""The answer's JSON line; a line of the program's own before it is passed on to stderr."""
		header = None
		while header is None:
			line = self.process.stdout.readline()
			if not line:
				raise Error("E_UNCLASSIFIED: the objectexplorer program ended (exit %s); the next call starts it again" % self.process.wait())
			try:
				found = json.loads(line)
			except ValueError:
				found = None
			if isinstance(found, dict) and found.get("id") == asked:
				header = found
			else:
				sys.stderr.write(line.decode("utf-8", "replace"))
		return header

	def ask(self, verb, **arguments):
		"""One request answered: (type, body bytes); a failure raises Error."""
		with self.lock:
			if self.process is None or self.process.poll() is not None:
				self._start()
			asked = self.next_id
			self.next_id += 1
			request = {"id": asked, "verb": verb}
			request.update({name: value for name, value in arguments.items() if value is not None})
			try:
				self.process.stdin.write((json.dumps(request) + "\n").encode("utf-8"))
				self.process.stdin.flush()
			except (BrokenPipeError, OSError):
				raise Error("E_UNCLASSIFIED: the objectexplorer program ended; the next call starts it again")
			header = self._answer_header(asked)
			body = self.process.stdout.read(header.get("length", 0)) if header.get("length", 0) > 0 else b""
		if "error" in header:
			raise _error_of(header["error"])
		else:
			return header.get("type"), body

	def read(self, uri, columns=None):
		"""A table of any format as a pyarrow.Table: a file on this disk or in a bucket (s3://, gs://,
		az://, abfss://), `!/` reaching inside (a.zip!/q4/orders.csv, book.xlsx!/Customers), a glob or
		a folder of parts. columns keeps those, in that order, each name with an optional :type
		(string, long, double, boolean, date, timestamp, binary)."""
		import pyarrow.ipc

		kind, body = self.ask("read", uri=os.fspath(uri), format="arrow", columns=list(columns) if columns is not None else None)
		return pyarrow.ipc.open_stream(body).read_all()

	def schema(self, uri):
		"""{"columns": [{"name", "type"}], "parts": [uri, …]} of a table, its rows not read."""
		kind, body = self.ask("schema", uri=os.fspath(uri))
		return json.loads(body)

	def parse(self, path):
		"""What the reader makes of a file: {"path", "format", "reader", "document"}, the document its
		view draws as plain data (bytes summarized as {"binary": <length>})."""
		kind, body = self.ask("parse", uri=os.fspath(path))
		return json.loads(body)

	def render(self, path, format="html", size=None):
		"""The file as a page or a picture: html, md or text as a str; png as bytes (size: pixels on its
		longer side, 1200)."""
		if format not in RENDER_FORMATS:
			raise ValueError("format is one of %s, not %s" % (", ".join(RENDER_FORMATS), format))
		kind, body = self.ask("render", uri=os.fspath(path), format=format, size=size)
		return body if kind == "png" else body.decode("utf-8")

	def version(self):
		"""The program's version."""
		kind, body = self.ask("version")
		return json.loads(body)["version"]

	def close(self):
		"""Ends the program: its stdin closed, it exits."""
		with self.lock:
			if self.process is not None and self.process.poll() is None:
				try:
					self.process.stdin.close()
					self.process.wait(timeout=10)
				except (OSError, subprocess.TimeoutExpired):
					self.process.kill()
					self.process.wait()
			self._let_go()


_default_session = None


def _session():
	global _default_session
	if _default_session is None:
		_default_session = Session()
		atexit.register(_default_session.close)
	return _default_session


def read(uri, columns=None):
	return _session().read(uri, columns)


def schema(uri):
	return _session().schema(uri)


def parse(path):
	return _session().parse(path)


def render(path, format="html", size=None):
	return _session().render(path, format, size)


def version():
	return _session().version()


read.__doc__ = Session.read.__doc__
schema.__doc__ = Session.schema.__doc__
parse.__doc__ = Session.parse.__doc__
render.__doc__ = Session.render.__doc__
version.__doc__ = Session.version.__doc__


# ---------------------------------------------------------------------------
# inside the app's notebook: a python cell's calls back into the app
# ---------------------------------------------------------------------------
#
# A URI means the same thing in a python cell as it does in a SQL cell: the app's storage service
# holds the sign-in and the cache, the bytes are copied once into ~/.objectexplorer/cache, and python
# is handed the path of the local copy. The call goes back over the session's own pipes
# (service/python/sessions.js): a {"op": "call"} line on the real stdout, and the next line on the real
# stdin is the answer. No port, no address to find, and nothing for another process to knock on.

# The object the cell was run from, {path, uri}: set by the session before every execute, since one
# session serves several notebooks.
current = {}


def _call(verb, **arguments):
	if os.environ.get("OBJECTEXPLORER_NOTEBOOK") != "1":
		raise RuntimeError("objectexplorer.%s works in a python cell of ObjectExplorer's notebook; here use read, schema, parse or render" % verb)
	sys.__stdout__.write(json.dumps({"op": "call", "verb": verb, **arguments}) + "\n")
	sys.__stdout__.flush()
	answer = json.loads(sys.__stdin__.readline() or "{}")
	if answer.get("ok"):
		return answer.get("value")
	else:
		raise RuntimeError(answer.get("error", "the app did not answer %s" % verb))


def glob(uri):
	"""In the notebook: the URIs a pattern matches, undownloaded. s3://bucket/y=*/*.parquet -> 40 URIs."""
	return _call("glob", uri=str(uri))


def paths(uri):
	"""In the notebook: local paths, globs expanded, every matching object copied into the cache."""
	return _call("localize", uri=str(uri))


def path(uri):
	"""In the notebook: one local path. A pattern matching nothing is an error rather than an empty
	answer, because the next line is going to open it."""
	found = paths(uri)
	if len(found) > 0:
		return found[0]
	else:
		raise FileNotFoundError(uri)


def stat(uri):
	"""In the notebook: {"size": int, "mtime": int}, or None when there is no such object."""
	return _call("stat", uri=str(uri))


def open(uri, mode="rb"):
	"""In the notebook: an open file over the local copy."""
	return builtins.open(path(uri), mode)


def query(sql):
	"""In the notebook: rows from the app's database, as a list of dicts. Whatever the SQL names (a
	local parquet, a csv, a .sav, a table of a DuckDB file) is read by the readers the app reads with."""
	return _call("query", sql=str(sql))


def frame(sql):
	"""In the notebook: the same as a DataFrame. Needs pandas in the venv."""
	import pandas

	return pandas.DataFrame(query(sql))


def uri():
	"""In the notebook: the URI of the object the cell was run from."""
	return current.get("uri", "")
