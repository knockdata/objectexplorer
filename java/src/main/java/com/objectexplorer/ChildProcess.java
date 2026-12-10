package com.objectexplorer;

import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.List;

/**
 * One `objectexplorer read` run. Its stderr goes to a file, so a long error never blocks its stdout, and on a
 * non-zero exit the first line of that file is the exception's message.
 */
class ChildProcess {

	private final List<String> commandLine;
	private final File errors;
	private final Process process;

	ChildProcess(List<String> commandLine) {
		this.commandLine = commandLine;
		try {
			errors = File.createTempFile("objectexplorer-read-", ".stderr");
			process = new ProcessBuilder(commandLine).redirectError(errors).start();
		}
		catch (IOException error) {
			throw new UncheckedIOException("could not run " + commandLine.get(0) + ": " + error.getMessage(), error);
		}
	}

	InputStream output() {
		return process.getInputStream();
	}

	String readAll() {
		try {
			return new String(process.getInputStream().readAllBytes(), StandardCharsets.UTF_8);
		}
		catch (IOException error) {
			throw new UncheckedIOException(error);
		}
	}

	// Waits for the end; a non-zero exit throws with stderr's first line.
	void finish() {
		try {
			int status = process.waitFor();
			String firstLine = firstLine();
			Files.deleteIfExists(errors.toPath());
			if (status == 0) {
				process.getInputStream().close();
			}
			else {
				throw new RuntimeException(firstLine.isEmpty() ? String.join(" ", commandLine) + " ended with exit status " + status : firstLine);
			}
		}
		catch (IOException error) {
			throw new UncheckedIOException(error);
		}
		catch (InterruptedException error) {
			Thread.currentThread().interrupt();
			throw new RuntimeException(error);
		}
	}

	void stop() {
		process.destroy();
		try {
			process.waitFor();
			Files.deleteIfExists(errors.toPath());
		}
		catch (IOException | InterruptedException error) {
			process.destroyForcibly();
		}
	}

	boolean failed() {
		boolean failed;
		try {
			failed = process.waitFor() != 0;
		}
		catch (InterruptedException error) {
			Thread.currentThread().interrupt();
			failed = true;
		}
		return failed;
	}

	private String firstLine() throws IOException {
		String firstLine = "";
		List<String> lines = Files.readAllLines(errors.toPath(), StandardCharsets.UTF_8);
		if (lines.size() > 0) {
			firstLine = lines.get(0);
		}
		return firstLine;
	}
}
