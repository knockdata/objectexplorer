package com.objectexplorer;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.Comparator;
import java.util.List;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;

/**
 * Finding the objectexplorer program on PATH, and downloading a release of it for Linux into
 * <local folder>/<version>/, atomically, so two executors on one machine do not collide.
 */
class Download {

	private static final String LATEST = "https://objectexplorer.com/download/linux-x64.tar.gz";
	private static final String RELEASE = "https://github.com/knockdata/objectexplorer/releases/download/v%s/objectexplorer-%s.tar.gz";
	private static final Pattern VERSION = Pattern.compile("/download/v([^/]+)/");
	private static final List<String> NAMES = List.of("objectexplorer", "ObjectExplorer", "objectexplorer.exe", "ObjectExplorer.exe");
	private static final List<String> MAC_APPLICATIONS = List.of(
		"/Applications/ObjectExplorer.app/Contents/MacOS/ObjectExplorer",
		System.getProperty("user.home") + "/Applications/ObjectExplorer.app/Contents/MacOS/ObjectExplorer");

	// The name to run when `objectexplorer` or `ObjectExplorer` is on PATH, else the Mac app's
	// program when it is installed, else null.
	static String findInstalled() {
		String found = null;
		String path = System.getenv("PATH");
		if (path != null) {
			for (String folder : path.split(File.pathSeparator)) {
				for (String name : NAMES) {
					if (found == null && new File(folder, name).canExecute()) {
						found = name;
					}
				}
			}
		}
		for (String application : MAC_APPLICATIONS) {
			if (found == null && new File(application).canExecute()) {
				found = application;
			}
		}
		return found;
	}

	// The latest release, read from where objectexplorer.com/download/<platform>.tar.gz redirects:
	// …/releases/download/v1.0.10/objectexplorer-linux-x64.tar.gz answers 1.0.10.
	static String latestVersion() {
		try {
			HttpURLConnection connection = (HttpURLConnection) new URL(LATEST).openConnection();
			connection.setInstanceFollowRedirects(false);
			connection.setRequestMethod("HEAD");
			connection.setConnectTimeout(20000);
			connection.setReadTimeout(20000);
			String location = connection.getHeaderField("Location");
			connection.disconnect();
			Matcher match = VERSION.matcher(location == null ? "" : location);
			String version;
			if (match.find()) {
				version = match.group(1);
			}
			else {
				throw new IOException(LATEST + " answered " + connection.getResponseCode() + " with no release in its Location: " + location);
			}
			return version;
		}
		catch (IOException error) {
			throw new UncheckedIOException("could not find the latest ObjectExplorer release; set " + Settings.PREFIX + "version or " + Settings.PREFIX + "program: " + error.getMessage(), error);
		}
	}

	static String platform() {
		String system = System.getProperty("os.name").toLowerCase();
		String architecture = System.getProperty("os.arch").toLowerCase();
		String platform;
		if (system.startsWith("linux") && (architecture.equals("amd64") || architecture.equals("x86_64"))) {
			platform = "linux-x64";
		}
		else if (system.startsWith("linux") && (architecture.equals("aarch64") || architecture.equals("arm64"))) {
			platform = "linux-arm64";
		}
		else {
			throw new UnsupportedOperationException("ObjectExplorer is downloaded only on Linux x64 and arm64; on " + System.getProperty("os.name") + " " + architecture + " install ObjectExplorer and put objectexplorer on PATH, or set " + Settings.PREFIX + "program to its path");
		}
		return platform;
	}

	// <folder>/<version>/objectexplorer, downloaded and unpacked the first time.
	static Path install(String version, Path folder) {
		return install(version, platform(), folder);
	}

	static synchronized Path install(String version, String platform, Path folder) {
		Path release = folder.resolve(version);
		Path program = release.resolve("objectexplorer");
		try {
			if (!Files.isExecutable(program)) {
				unpack(String.format(RELEASE, version, platform), folder, release);
			}
			if (Files.isExecutable(program)) {
				return program;
			}
			else {
				throw new IOException("no objectexplorer program in the release at " + release);
			}
		}
		catch (IOException | InterruptedException error) {
			throw new IllegalStateException("could not download ObjectExplorer " + version + ": " + error.getMessage(), error);
		}
	}

	// Into a folder of its own first, then renamed to <version> in one step; when another
	// process was quicker, its copy stays and this one is deleted.
	private static void unpack(String url, Path folder, Path release) throws IOException, InterruptedException {
		Path temporary = Files.createTempDirectory(folder, release.getFileName() + ".download-");
		Path archive = temporary.resolve("release.tar.gz");
		try (InputStream body = new URL(url).openStream()) {
			Files.copy(body, archive);
		}
		Process tar = new ProcessBuilder("tar", "-xzf", archive.toString(), "-C", temporary.toString()).inheritIO().start();
		if (tar.waitFor() == 0) {
			Files.delete(archive);
			moveOrDiscard(temporary, release);
		}
		else {
			deleteFolder(temporary);
			throw new IOException("tar could not unpack " + url);
		}
	}

	private static void moveOrDiscard(Path temporary, Path release) throws IOException {
		try {
			Files.move(temporary, release, StandardCopyOption.ATOMIC_MOVE);
		}
		catch (IOException taken) {
			deleteFolder(temporary);
		}
	}

	private static void deleteFolder(Path folder) throws IOException {
		try (Stream<Path> paths = Files.walk(folder)) {
			for (Path path : paths.sorted(Comparator.reverseOrder()).toList()) {
				Files.delete(path);
			}
		}
	}
}
