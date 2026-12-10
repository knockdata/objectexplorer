package com.objectexplorer;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;

import org.apache.spark.sql.connector.catalog.SupportsRead;
import org.apache.spark.sql.connector.catalog.TableCapability;
import org.apache.spark.sql.connector.read.ScanBuilder;
import org.apache.spark.sql.types.DataType;
import org.apache.spark.sql.types.DataTypes;
import org.apache.spark.sql.types.StructField;
import org.apache.spark.sql.types.StructType;
import org.apache.spark.sql.util.CaseInsensitiveStringMap;

/**
 * A file (or a sheet, a table, a file in an archive) as a Spark table. Its columns and its parts
 * come from `objectexplorer read <uri> --schema` on the driver; each part is read on an executor.
 */
class ObjectTable implements SupportsRead {

	private final String uri;
	private final StructType schema;
	private final List<String> parts;
	private final Settings settings;

	private ObjectTable(String uri, StructType schema, List<String> parts, Settings settings) {
		this.uri = uri;
		this.schema = schema;
		this.parts = parts;
		this.settings = settings;
	}

	// {"columns":[{"name":"region","type":"string"},…],"parts":["s3://b/2026/a.parquet",…]}
	static ObjectTable open(String uri, Settings settings) {
		ChildProcess child = new ChildProcess(settings.commandLine(uri, List.of("--schema")));
		String answer = child.readAll();
		child.finish();
		try {
			JsonNode json = new ObjectMapper().readTree(answer);
			List<StructField> fields = new ArrayList<>();
			for (JsonNode column : json.get("columns")) {
				fields.add(DataTypes.createStructField(column.get("name").asText(), sparkType(column.get("type").asText()), true));
			}
			List<String> parts = new ArrayList<>();
			for (JsonNode part : json.get("parts")) {
				parts.add(part.asText());
			}
			return new ObjectTable(uri, DataTypes.createStructType(fields), parts, settings);
		}
		catch (IOException error) {
			throw new UncheckedIOException("objectexplorer read " + uri + " --schema answered no JSON: " + answer, error);
		}
	}

	static DataType sparkType(String type) {
		DataType sparkType;
		switch (type) {
			case "long" -> sparkType = DataTypes.LongType;
			case "double" -> sparkType = DataTypes.DoubleType;
			case "boolean" -> sparkType = DataTypes.BooleanType;
			case "date" -> sparkType = DataTypes.DateType;
			case "timestamp" -> sparkType = DataTypes.TimestampType;
			case "binary" -> sparkType = DataTypes.BinaryType;
			default -> sparkType = DataTypes.StringType;
		}
		return sparkType;
	}

	@Override
	public String name() {
		return uri;
	}

	@Override
	public StructType schema() {
		return schema;
	}

	@Override
	public Set<TableCapability> capabilities() {
		return Set.of(TableCapability.BATCH_READ);
	}

	@Override
	public ScanBuilder newScanBuilder(CaseInsensitiveStringMap options) {
		return new ObjectScan(schema, parts, settings);
	}
}
