const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const {
  buildWindowUrl,
  findFreePort,
  resolveServerCommand,
  startServer,
  stopServer,
} = require("../server");

test("buildWindowUrl routes lite vs full profiles on loopback", () => {
  assert.equal(buildWindowUrl(8765, "full"), "http://127.0.0.1:8765/");
  assert.equal(buildWindowUrl(8765, "agents"), "http://127.0.0.1:8765/");
  assert.equal(buildWindowUrl(8765, "lite"), "http://127.0.0.1:8765/lite.html");
});

test("findFreePort returns a usable ephemeral loopback port", async () => {
  const port = await findFreePort();
  assert.equal(typeof port, "number");
  assert.ok(port > 1024 && port <= 65535);
});

test("resolveServerCommand honors explicit binary override and profile args", () => {
  const spec = resolveServerCommand({
    bin: "/opt/guiaagent/guiaagent",
    port: 8799,
    profile: "agents",
  });
  assert.equal(spec.command, "/opt/guiaagent/guiaagent");
  assert.deepEqual(spec.args, [
    "serve",
    "--host",
    "127.0.0.1",
    "--port",
    "8799",
    "--no-browser",
    "--profile",
    "agents",
  ]);
});

test("startServer launches real GuiaAgent backend, passes health/bootstrap, and stops cleanly", async () => {
  const repoRoot = path.resolve(__dirname, "..", "..");
  const venvBin = path.join(
    repoRoot,
    ".venv",
    process.platform === "win32" ? "Scripts" : "bin",
    process.platform === "win32" ? "guiaagent.exe" : "guiaagent",
  );
  if (!fs.existsSync(venvBin)) {
    return;
  }

  const tmpHome = fs.mkdtempSync(path.join(os.tmpdir(), "guiaagent-desktop-test-"));
  let handle = null;
  try {
    handle = await startServer({
      bin: venvBin,
      profile: "agents",
      homeDir: tmpHome,
      timeoutMs: 15000,
    });
    assert.ok(handle.port > 0);
    assert.equal(handle.url, `http://127.0.0.1:${handle.port}/`);

    const bootstrapResp = await fetch(`http://127.0.0.1:${handle.port}/api/bootstrap`);
    assert.equal(bootstrapResp.status, 200);
    const bootstrap = await bootstrapResp.json();
    assert.equal(bootstrap.profile, "agents");

    const mcpResp = await fetch(`http://127.0.0.1:${handle.port}/api/mcp/servers`);
    assert.equal(mcpResp.status, 403);
  } finally {
    if (handle) {
      await stopServer(handle);
    }
    fs.rmSync(tmpHome, { recursive: true, force: true });
  }
});
