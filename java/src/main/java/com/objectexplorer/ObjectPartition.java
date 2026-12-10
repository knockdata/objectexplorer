package com.objectexplorer;

import org.apache.spark.sql.connector.read.InputPartition;
import org.apache.spark.sql.types.StructType;

/** One part (one file, one sheet) and what to read of it, sent to an executor. */
class ObjectPartition implements InputPartition {

	final String part;
	final StructType columns;
	final Settings settings;

	ObjectPartition(String part, StructType columns, Settings settings) {
		this.part = part;
		this.columns = columns;
		this.settings = settings;
	}
}
