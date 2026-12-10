package com.objectexplorer;

import java.util.List;

import org.apache.spark.sql.connector.read.Batch;
import org.apache.spark.sql.connector.read.InputPartition;
import org.apache.spark.sql.connector.read.PartitionReaderFactory;
import org.apache.spark.sql.connector.read.Scan;
import org.apache.spark.sql.connector.read.ScanBuilder;
import org.apache.spark.sql.connector.read.SupportsPushDownRequiredColumns;
import org.apache.spark.sql.types.StructType;

/**
 * The scan of one table: the columns the query needs (pruned), one partition per part.
 */
class ObjectScan implements ScanBuilder, SupportsPushDownRequiredColumns, Scan, Batch {

	private StructType columns;
	private final List<String> parts;
	private final Settings settings;

	ObjectScan(StructType columns, List<String> parts, Settings settings) {
		this.columns = columns;
		this.parts = parts;
		this.settings = settings;
	}

	@Override
	public void pruneColumns(StructType required) {
		columns = required;
	}

	@Override
	public Scan build() {
		return this;
	}

	@Override
	public StructType readSchema() {
		return columns;
	}

	@Override
	public Batch toBatch() {
		return this;
	}

	@Override
	public InputPartition[] planInputPartitions() {
		return parts.stream().map((part) -> new ObjectPartition(part, columns, settings)).toArray(InputPartition[]::new);
	}

	@Override
	public PartitionReaderFactory createReaderFactory() {
		return new ObjectReaderFactory();
	}
}
