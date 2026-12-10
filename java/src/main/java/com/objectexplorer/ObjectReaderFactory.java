package com.objectexplorer;

import org.apache.spark.sql.catalyst.InternalRow;
import org.apache.spark.sql.connector.read.InputPartition;
import org.apache.spark.sql.connector.read.PartitionReader;
import org.apache.spark.sql.connector.read.PartitionReaderFactory;
import org.apache.spark.sql.vectorized.ColumnarBatch;

/** Reads every part as Arrow columns; there is no row reader. */
class ObjectReaderFactory implements PartitionReaderFactory {

	@Override
	public boolean supportColumnarReads(InputPartition partition) {
		return true;
	}

	@Override
	public PartitionReader<ColumnarBatch> createColumnarReader(InputPartition partition) {
		return new ArrowPartitionReader((ObjectPartition) partition);
	}

	@Override
	public PartitionReader<InternalRow> createReader(InputPartition partition) {
		throw new UnsupportedOperationException("ObjectExplorer tables are read as columns");
	}
}
