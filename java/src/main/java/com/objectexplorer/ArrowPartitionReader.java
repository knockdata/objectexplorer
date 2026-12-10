package com.objectexplorer;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

import org.apache.arrow.memory.BufferAllocator;
import org.apache.arrow.memory.RootAllocator;
import org.apache.arrow.vector.FieldVector;
import org.apache.arrow.vector.ipc.ArrowStreamReader;
import org.apache.spark.sql.connector.read.PartitionReader;
import org.apache.spark.sql.types.StructField;
import org.apache.spark.sql.vectorized.ArrowColumnVector;
import org.apache.spark.sql.vectorized.ColumnVector;
import org.apache.spark.sql.vectorized.ColumnarBatch;

/**
 * Runs `objectexplorer read <part> --arrow --columns name:type,…` and hands its Arrow stream to Spark batch by batch.
 *
 * Each column is asked with the type of the schema (Spark's type names are the contract's: long,
 * double, string …), so every part of a glob streams the first part's types.
 * With no column asked (`count(*)`), the stream still carries the row count of each batch.
 */
class ArrowPartitionReader implements PartitionReader<ColumnarBatch> {

	private final boolean countOnly;
	private final ChildProcess child;
	private final BufferAllocator allocator;
	private final ArrowStreamReader reader;
	private ColumnarBatch batch;

	ArrowPartitionReader(ObjectPartition partition) {
		List<String> columns = new ArrayList<>();
		for (StructField field : partition.columns.fields()) {
			columns.add(field.name() + ":" + field.dataType().typeName());
		}
		countOnly = columns.isEmpty();
		List<String> mode = new ArrayList<>(List.of("--arrow"));
		if (!countOnly) {
			mode.add("--columns");
			mode.add(String.join(",", columns));
		}
		child = new ChildProcess(partition.settings.commandLine(partition.part, mode));
		allocator = new RootAllocator(Long.MAX_VALUE);
		reader = new ArrowStreamReader(child.output(), allocator);
	}

	@Override
	public boolean next() throws IOException {
		boolean loaded;
		try {
			loaded = reader.loadNextBatch();
		}
		catch (IOException error) {
			if (child.failed()) {
				child.finish();
			}
			throw error;
		}
		if (loaded) {
			batch = toBatch();
		}
		else {
			child.finish();
		}
		return loaded;
	}

	@Override
	public ColumnarBatch get() {
		return batch;
	}

	@Override
	public void close() throws IOException {
		reader.close();
		child.stop();
		allocator.close();
	}

	private ColumnarBatch toBatch() throws IOException {
		int rows = reader.getVectorSchemaRoot().getRowCount();
		List<ColumnVector> vectors = new ArrayList<>();
		if (!countOnly) {
			for (FieldVector vector : reader.getVectorSchemaRoot().getFieldVectors()) {
				vectors.add(new ArrowColumnVector(vector));
			}
		}
		return new ColumnarBatch(vectors.toArray(new ColumnVector[0]), rows);
	}
}
