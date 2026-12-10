#!/usr/bin/env python3
# A stand-in for `objectexplorer read`, for testing the jar before the real program exists.
# It answers the same contract for local .csv, .parquet, .sav, .xlsx!/<sheet> and .zip!/<file>,
# and writes each call it gets into <cache>/calls.log so the test sees --cache and --set.
import fnmatch
import glob
import io
import json
import os
import sys
import zipfile

import pandas
import pyarrow
import pyarrow.csv
import pyarrow.ipc
import pyarrow.parquet

TYPES = {
	"string": pyarrow.string(),
	"long": pyarrow.int64(),
	"double": pyarrow.float64(),
	"boolean": pyarrow.bool_(),
	"date": pyarrow.date32(),
	"timestamp": pyarrow.timestamp("us", tz="UTC"),
	"binary": pyarrow.binary(),
}


def contract_type(arrow_type):
	name = "string"
	if pyarrow.types.is_integer(arrow_type):
		name = "long"
	elif pyarrow.types.is_floating(arrow_type):
		name = "double"
	elif pyarrow.types.is_boolean(arrow_type):
		name = "boolean"
	elif pyarrow.types.is_date(arrow_type):
		name = "date"
	elif pyarrow.types.is_timestamp(arrow_type):
		name = "timestamp"
	elif pyarrow.types.is_binary(arrow_type):
		name = "binary"
	return name


def read_bytes(name, data):
	if name.endswith(".csv"):
		table = pyarrow.csv.read_csv(io.BytesIO(data))
	elif name.endswith(".parquet"):
		table = pyarrow.parquet.read_table(io.BytesIO(data))
	else:
		raise ValueError(f"E_FORMAT_UNSUPPORTED [{name}]: the stub reads csv and parquet inside an archive")
	return table


def read_table(uri):
	path = uri.removeprefix("file://")
	outer, _, inner = path.partition("!/")
	if not os.path.exists(outer):
		raise FileNotFoundError(f"E_FILE_NOT_FOUND [{outer}]: no such file")
	if outer.endswith(".zip"):
		with zipfile.ZipFile(outer) as archive:
			table = read_bytes(inner, archive.read(inner))
	elif outer.endswith(".xlsx"):
		table = pyarrow.Table.from_pandas(pandas.read_excel(outer, sheet_name=inner or 0), preserve_index=False)
	elif outer.endswith(".sav"):
		table = pyarrow.Table.from_pandas(pandas.read_spss(outer, convert_categoricals=True), preserve_index=False)
	else:
		with open(outer, "rb") as file:
			table = read_bytes(outer, file.read())
	columns = [table.column(name).cast(TYPES[contract_type(table.schema.field(name).type)]) for name in table.column_names]
	return pyarrow.table(columns, names=table.column_names)


def parts_of(uri):
	parts = [uri]
	if "*" in uri:
		parts = sorted(glob.glob(uri.removeprefix("file://")))
	return parts


def main(arguments):
	uri = arguments[2]
	options = {"--set": []}
	index = 3
	while index < len(arguments):
		if arguments[index] in ("--schema", "--arrow"):
			options["mode"] = arguments[index]
			index += 1
		elif arguments[index] == "--set":
			options["--set"].append(arguments[index + 1])
			index += 2
		else:
			options[arguments[index]] = arguments[index + 1]
			index += 2
	if "--cache" in options:
		os.makedirs(options["--cache"], exist_ok=True)
		with open(os.path.join(options["--cache"], "calls.log"), "a") as log:
			log.write(" ".join(arguments[1:]) + "\n")
	parts = parts_of(uri)
	if options["mode"] == "--schema":
		table = read_table(parts[0])
		columns = [{"name": name, "type": contract_type(table.schema.field(name).type)} for name in table.column_names]
		print(json.dumps({"columns": columns, "parts": parts}))
	else:
		table = read_table(uri)
		if "--columns" in options:
			names = []
			for column in options["--columns"].split(","):
				name, _, type_name = column.partition(":")
				if type_name:
					table = table.set_column(table.column_names.index(name), name, table.column(name).cast(TYPES[type_name]))
				names.append(name)
			table = table.select(names)
		with pyarrow.ipc.new_stream(sys.stdout.buffer, table.schema) as writer:
			writer.write_table(table, max_chunksize=65536)


if __name__ == "__main__":
	try:
		main(sys.argv)
	except Exception as error:
		message = str(error)
		if not message.startswith("E_"):
			message = f"E_STUB_FAILED [{sys.argv[2]}]: {message}"
		print(message, file=sys.stderr)
		sys.exit(1)
