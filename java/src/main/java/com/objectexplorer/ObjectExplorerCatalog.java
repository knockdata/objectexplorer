package com.objectexplorer;

import java.io.File;
import java.util.List;

import org.apache.spark.sql.catalyst.analysis.NoSuchTableException;
import org.apache.spark.sql.connector.catalog.DelegatingCatalogExtension;
import org.apache.spark.sql.connector.catalog.Identifier;
import org.apache.spark.sql.connector.catalog.Table;
import org.apache.spark.sql.util.CaseInsensitiveStringMap;

/**
 * Spark's session catalog with ObjectExplorer in front of it:
 *
 *   spark.sql.catalog.spark_catalog=com.objectexplorer.ObjectExplorerCatalog
 *
 * A table name with a cloud scheme or a local path (absolute, or starting with ~/ ./ ../) is a file
 * ObjectExplorer reads (`s3://sales/orders-2026.zip!/q4/orders.csv`, `./data/sales.xlsx!/Orders`);
 * every other name goes to the catalog Spark would have used anyway, through DelegatingCatalogExtension.
 */
public class ObjectExplorerCatalog extends DelegatingCatalogExtension {

	private static final List<String> SCHEMES = List.of("s3://", "gs://", "gcs://", "az://", "abfs://", "abfss://", "file://");
	private static final List<String> RELATIVE = List.of("./", "../", ".\\", "..\\");

	private CaseInsensitiveStringMap catalogOptions = CaseInsensitiveStringMap.empty();

	@Override
	public void initialize(String name, CaseInsensitiveStringMap options) {
		super.initialize(name, options);
		catalogOptions = options;
	}

	// The namespace is left out on purpose: `FROM `gs://b/a.csv`` reaches the catalog as the current
	// namespace plus that one name, so the name alone says whether it is ours.
	@Override
	public Table loadTable(Identifier identifier) throws NoSuchTableException {
		Table table;
		if (isOurs(identifier.name())) {
			table = ObjectTable.open(resolve(identifier.name()), Settings.read(catalogOptions));
		}
		else {
			table = super.loadTable(identifier);
		}
		return table;
	}

	@Override
	public boolean tableExists(Identifier identifier) {
		boolean exists;
		if (isOurs(identifier.name())) {
			exists = true;
		}
		else {
			exists = super.tableExists(identifier);
		}
		return exists;
	}

	static boolean isOurs(String name) {
		String lowerCase = name.toLowerCase();
		boolean hasScheme = SCHEMES.stream().anyMatch(lowerCase::startsWith);
		return hasScheme || isRelative(name) || name.startsWith("~/") || new File(name).isAbsolute();
	}

	private static boolean isRelative(String name) {
		return RELATIVE.stream().anyMatch(name::startsWith);
	}

	// ~/ is the user's home folder, ./ and ../ the driver's working folder; the rest is as written.
	static String resolve(String name) {
		String resolved = name;
		if (name.startsWith("~/")) {
			resolved = new File(System.getProperty("user.home"), name.substring(2)).getPath();
		}
		else if (isRelative(name)) {
			resolved = new File(System.getProperty("user.dir"), name).toPath().normalize().toString();
		}
		return resolved;
	}
}
