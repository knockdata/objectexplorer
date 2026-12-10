package com.objectexplorer;

import java.nio.file.Path;

/**
 * Resolves the latest release and downloads it for Linux x64, without running it (this check also
 * runs on a Mac).
 *   java -cp <jar>:target/test-classes com.objectexplorer.DownloadCheck <folder>
 */
public class DownloadCheck {

	public static void main(String[] arguments) {
		String version = Download.latestVersion();
		System.out.println("latest: " + version);
		Path program = Download.install(version, "linux-x64", Path.of(arguments[0]));
		System.out.println("program: " + program + " (" + program.toFile().length() + " bytes)");
		System.out.println("again, no download: " + Download.install(version, "linux-x64", Path.of(arguments[0])));
	}
}
