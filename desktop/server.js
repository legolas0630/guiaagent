/**
 * Loopback server lifecycle helper for the GuiaAgent desktop shell.
 *
 * Kept Electron-free so it can be unit-tested and integration-tested directly
 * under Node.js without needing a GUI display server.
 */

const { spawn } = require("node:child_process");
const fs = require("node:fs");
const net = require("node:net");
const path = require("node:path");

function buildWindowUrl(port, profile = "full") {
  const normalized = String(profile || "full").toLowerCase();
  const suffix = normalized === "lite" ? "/lite.html" : "/";
  return `http://127.0.0.1:${port}${suffix}`;
}

function findFreePort(host = "127.0.0.1") {
  return new Promise((resolve, reject) => {
    const server = net.createServer();
    server.unref();
    server.on("error", reject);
    server.listen(0, host, () => {
      const address = server.address();
      const port = typeof address === "object" && address ? address.port : 0;
      server.close(() => resolve(port));
    });
  });
}

function resolveServerCommand({
  bin = null,
  port = 8765,
  profile = "full",
  resourcesPath = null,
  repoRoot = null,
} = {}) {
  const serveArgs = [
    "serve",
    "--host",
    "127.0.0.1",
    "--port",
    String(port),
    "--no-browser",
    "--profile",
    profile || "full",
  ];

  const explicit = bin || process.env.GUIAAGENT_BIN;
  if (explicit) {
    return { command: explicit, args: serveArgs };
  }

  const exeName = process.platform === "win32" ? "guiaagent.exe" : "guiaagent";
  if (resourcesPath) {
    const bundled = path.join(resourcesPath, "guiaagent", exeName);
    if (fs.existsSync(bundled)) {
      return { command: bundled, args: serveArgs };
    }
  }

  const root = repoRoot || path.resolve(__dirname, "..");
  const venvBin = path.join(
    root,
    ".venv",
    process.platform === "win32" ? "Scripts" : "bin",
    exeName,
  );
  if (fs.existsSync(venvBin)) {
    return { command: venvBin, args: serveArgs };
  }

  return { command: "uv", args: ["run", "guiaagent", ...serveArgs] };
}

async function waitForHealth(port, child, timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  const healthUrl = `http://127.0.0.1:${port}/api/health`;
  while (Date.now() < deadline) {
    if (child && child.exitCode !== null) {
      throw new Error(`GuiaAgent backend exited early with code ${child.exitCode}.`);
    }
    try {
      const response = await fetch(healthUrl);
      if (response.ok) {
        const data = await response.json();
        if (data && data.status === "ok") {
          return data;
        }
      }
    } catch {
      // Server still booting.
    }
    await new Promise((resolve) => setTimeout(resolve, 150));
  }
  throw new Error(`Timed out waiting for GuiaAgent health check at ${healthUrl}.`);
}

async function startServer({
  bin = null,
  port = null,
  profile = "full",
  homeDir = null,
  resourcesPath = null,
  repoRoot = null,
  timeoutMs = 20000,
} = {}) {
  const effectivePort = port || (await findFreePort("127.0.0.1"));
  const spec = resolveServerCommand({
    bin,
    port: effectivePort,
    profile,
    resourcesPath,
    repoRoot,
  });

  const env = { ...process.env };
  if (homeDir) {
    fs.mkdirSync(homeDir, { recursive: true });
    env.GUIAAGENT_HOME = homeDir;
  }

  const logs = [];
  const child = spawn(spec.command, spec.args, {
    cwd: repoRoot || path.resolve(__dirname, ".."),
    env,
    stdio: ["ignore", "pipe", "pipe"],
  });

  const capture = (chunk) => {
    logs.push(chunk.toString("utf-8"));
    if (logs.length > 50) logs.shift();
  };
  if (child.stdout) child.stdout.on("data", capture);
  if (child.stderr) child.stderr.on("data", capture);

  try {
    await waitForHealth(effectivePort, child, timeoutMs);
  } catch (error) {
    await stopServer({ child });
    const tail = logs.join("").trim();
    throw new Error(tail ? `${error.message}\n${tail}` : error.message);
  }

  return {
    child,
    port: effectivePort,
    profile,
    url: buildWindowUrl(effectivePort, profile),
  };
}

function stopServer(handle, graceMs = 4000) {
  const child = handle && handle.child;
  if (!child || child.exitCode !== null) {
    return Promise.resolve();
  }
  return new Promise((resolve) => {
    let settled = false;
    const done = () => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      resolve();
    };
    child.once("exit", done);
    const timer = setTimeout(() => {
      if (child.exitCode === null) {
        try {
          child.kill("SIGKILL");
        } catch {
          // Process already exited.
        }
      }
      done();
    }, graceMs);
    try {
      child.kill("SIGTERM");
    } catch {
      done();
    }
  });
}

module.exports = {
  buildWindowUrl,
  findFreePort,
  resolveServerCommand,
  waitForHealth,
  startServer,
  stopServer,
};
