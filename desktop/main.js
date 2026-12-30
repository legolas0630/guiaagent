/**
 * Electron desktop wrapper for GuiaAgent.
 *
 * Hosts the existing loopback FastAPI + static UI without changing the web
 * contract. Data is stored under app.getPath("userData") via GUIAAGENT_HOME.
 */

const path = require("node:path");
const { app, BrowserWindow, dialog, shell } = require("electron");
const { startServer, stopServer } = require("./server");

let serverHandle = null;
let mainWindow = null;

function parseProfileArg(argv) {
  if (argv.includes("--lite")) return "lite";
  const idx = argv.indexOf("--profile");
  if (idx !== -1 && argv[idx + 1]) {
    const value = String(argv[idx + 1]).toLowerCase();
    if (["lite", "agents", "full"].includes(value)) return value;
  }
  return process.env.GUIAAGENT_PROFILE || "full";
}

async function createWindow() {
  const profile = parseProfileArg(process.argv);
  const homeDir = path.join(app.getPath("userData"), "guiaagent-home");

  serverHandle = await startServer({
    profile,
    homeDir,
    resourcesPath: process.resourcesPath,
    repoRoot: path.resolve(__dirname, ".."),
  });

  mainWindow = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 420,
    minHeight: 600,
    title: profile === "lite" ? "GuiaAgent Lite" : "GuiaAgent",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });

  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    if (url.startsWith("http://127.0.0.1:") || url.startsWith("http://localhost:")) {
      return { action: "allow" };
    }
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });

  await mainWindow.loadURL(serverHandle.url);
}

app.whenReady().then(async () => {
  try {
    await createWindow();
  } catch (error) {
    dialog.showErrorBox(
      "GuiaAgent could not start",
      error instanceof Error ? error.message : String(error),
    );
    app.quit();
  }
});

app.on("before-quit", async () => {
  if (serverHandle) {
    const handle = serverHandle;
    serverHandle = null;
    await stopServer(handle);
  }
});

app.on("window-all-closed", async () => {
  if (serverHandle) {
    const handle = serverHandle;
    serverHandle = null;
    await stopServer(handle);
  }
  app.quit();
});
