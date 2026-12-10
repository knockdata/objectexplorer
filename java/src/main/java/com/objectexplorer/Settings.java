package com.objectexplorer;

import java.io.File;
import java.io.IOException;
import java.io.Serializable;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import org.apache.spark.SparkEnv;
import org.apache.spark.sql.SparkSession;
import org.apache.spark.sql.util.CaseInsensitiveStringMap;

import scala.Tuple2;

/**
 * What the driver decided for one query, handed to every executor inside the partitions:
 * which objectexplorer program to run, and the `--set` options.
 *
 * Which program: the option `program` when set; else `objectexplorer` (or `ObjectExplorer`) on the
 * driver's PATH, run by that name on every machine, or the Mac app in /Applications or ~/Applications; else the release (the option `version`, or the
 * latest resolved here once) downloaded into each machine's local folder.
 *
 * Every option is read as PREFIX + name from the session, or as name from the catalog's options.
 */
class Settings implements Serializable {

	static final String PREFIX = "spark.objectexplorer.";

	final String command;
	final String version;
	final Map<String, String> options;

	private Settings(String command, String version, Map<String, String> options) {
		this.command = command;
		this.version = version;
		this.options = options;
	}

	// On the driver: the catalog's own options, then the session's PREFIX options over them.
	static Settings read(CaseInsensitiveStringMap catalogOptions) {
		Map<String, String> values = new TreeMap<>(catalogOptions.asCaseSensitiveMap());
		scala.collection.Iterator<Tuple2<String, String>> entries = SparkSession.active().conf().getAll().iterator();
		while (entries.hasNext()) {
			Tuple2<String, String> entry = entries.next();
			if (entry._1().startsWith(PREFIX)) {
				values.put(entry._1().substring(PREFIX.length()), entry._2());
			}
		}
		String configured = values.remove("program");
		String pinned = values.remove("version");
		String installed = Download.findInstalled();
		Settings settings;
		if (configured != null) {
			settings = new Settings(configured, "", values);
		}
		else if (installed != null) {
			settings = new Settings(installed, "", values);
		}
		else if (pinned != null) {
			settings = new Settings("", pinned, values);
		}
		else {
			settings = new Settings("", Download.latestVersion(), values);
		}
		return settings;
	}

	// On this machine: `objectexplorer read <uri> <mode…> --cache <folder> --set name=value …`
	List<String> commandLine(String uri, List<String> mode) {
		Path folder = localFolder();
		List<String> line = new ArrayList<>();
		line.add(program(folder));
		line.add("read");
		line.add(uri);
		line.addAll(mode);
		line.add("--cache");
		line.add(folder.resolve("cache").toString());
		for (Map.Entry<String, String> option : options.entrySet()) {
			line.add("--set");
			line.add(option.getKey() + "=" + option.getValue());
		}
		return line;
	}

	private String program(Path folder) {
		String program;
		if (command.isEmpty()) {
			program = Download.install(version, folder).toString();
		}
		else {
			program = command;
		}
		return program;
	}

	// <first entry of spark.local.dir, else java.io.tmpdir>/objectexplorer
	static Path localFolder() {
		String fallback = System.getProperty("java.io.tmpdir");
		String directories = System.getenv("SPARK_LOCAL_DIRS");
		if (directories == null && SparkEnv.get() != null) {
			directories = SparkEnv.get().conf().get("spark.local.dir", fallback);
		}
		if (directories == null) {
			directories = fallback;
		}
		Path folder = new File(directories.split(",")[0].trim(), "objectexplorer").toPath();
		try {
			Files.createDirectories(folder);
		}
		catch (IOException error) {
			throw new UncheckedIOException(error);
		}
		return folder;
	}
}
