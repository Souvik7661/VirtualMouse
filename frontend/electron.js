const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const { spawn } = require("child_process");

const isDev = process.env.NODE_ENV === "development" || !app.isPackaged;

let mainWindow;
let pythonProcess = null;

function startBackend() {
  const backendPath = path.join(__dirname, "..", "backend");
  const pythonBin = path.join(__dirname, "..", ".venv", "bin", "python");

  console.log("[JARVIS Electron] Starting Python AI engine...");
  pythonProcess = spawn(pythonBin, ["main.py"], {
    cwd: backendPath,
    stdio: "inherit",
    env: { ...process.env },
  });

  pythonProcess.on("error", (err) => {
    console.error("[JARVIS Electron] Failed to launch Python backend:", err);
  });

  pythonProcess.on("exit", (code, signal) => {
    console.log(`[JARVIS Electron] Python backend exited with code ${code}, signal ${signal}`);
  });
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 800,
    minWidth: 960,
    minHeight: 640,
    frame: false,
    transparent: false,
    backgroundColor: "#0a0a1a",
    titleBarStyle: "hiddenInset",
    trafficLightPosition: { x: 16, y: 16 },
    webPreferences: {
      nodeIntegration: false,
      contextIsolation: true,
      preload: path.join(__dirname, "preload.js"),
    },
    icon: path.join(__dirname, "public", "icon.png"),
  });

  if (isDev) {
    mainWindow.loadURL("http://localhost:5173");
    mainWindow.webContents.openDevTools({ mode: "detach" });
  } else {
    mainWindow.loadFile(path.join(__dirname, "dist", "index.html"));
  }

  // Open external links in default browser
  mainWindow.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: "deny" };
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

app.whenReady().then(() => {
  startBackend();
  createWindow();
  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on("will-quit", () => {
  if (pythonProcess) {
    console.log("[JARVIS Electron] Stopping Python backend process...");
    pythonProcess.kill("SIGINT");
  }
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

// IPC: window controls
ipcMain.on("window-minimize", () => mainWindow?.minimize());
ipcMain.on("window-maximize", () => {
  if (mainWindow?.isMaximized()) mainWindow.unmaximize();
  else mainWindow?.maximize();
});
ipcMain.on("window-close", () => mainWindow?.close());
