import express from "express";
import mongoose from "mongoose";
import cors from "cors";
import dotenv from "dotenv";
import { fileURLToPath } from 'url';
import authRoutes from "./route/authroute.js";
import sentenceRoutes from "./route/sentenceRoute.js";
import adminAuthRoutes from "./route/adminAuth.js";
import adminPanelRoutes from "./route/adminPanel.js";
import { spawn } from "child_process";
import path from "path";
import fs from "fs";

dotenv.config();
const app = express();

// ESM-safe __dirname
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// Middlewares
app.use(
  cors({
    origin: process.env.CLIENT_URL || "http://localhost:5173",
    credentials: true,
  })
);
app.use(express.json({ limit: "10mb" }));
app.use(express.urlencoded({ extended: true }));

// Mount API routes (mounted to match client expectations)
app.use("/api/auth", authRoutes);
app.use("/api/sentences", sentenceRoutes);
// Client expects admin login at /api/admin/login
app.use("/api/admin", adminAuthRoutes);
// Client expects admin panel endpoints under /api/admin-panel
app.use("/api/admin-panel", adminPanelRoutes);

// Public / User Routes
app.post("/api/open-webcam", (req, res) => {
  try {
    // Resolve gui_main.py path relative to the Server directory (app/gui_main.py)
    let guiPath = path.resolve(__dirname, "..", "gui_main.py");
    // If that file doesn't exist, fall back to the simple lightweight GUI we added
    const simpleGuiPath = path.resolve(__dirname, "..", "..", "app", "simple_gui.py");
    if (!fs.existsSync(guiPath) && fs.existsSync(simpleGuiPath)) {
      guiPath = simpleGuiPath;
    }

    // Prefer project's venv python if it exists, otherwise fall back to system `python`
    // Allow overriding Python executable via environment variable `SIGN2VOICE_PYTHON`.
    // Prefer a project virtualenv if present, otherwise fall back to system `python`.
    const venvPython = path.resolve(__dirname, "..", "..", ".venv", "Scripts", "python.exe");
    const pythonExe = process.env.SIGN2VOICE_PYTHON || (fs.existsSync(venvPython) ? venvPython : "python");

    const LOG_DIR = path.resolve(__dirname, "..", "logs");
    try { fs.mkdirSync(LOG_DIR, { recursive: true }); } catch (e) {}
    const LOGFILE = path.resolve(LOG_DIR, "server_run.log");
    const PY_OUT = path.resolve(LOG_DIR, `python_stdout_${Date.now()}.log`);
    const PY_ERR = path.resolve(LOG_DIR, `python_stderr_${Date.now()}.log`);

    fs.appendFileSync(LOGFILE, `Spawn request: python=${pythonExe} gui=${guiPath} pid=${process.pid}\n`);

    // Spawn with explicit stdio redirected to files to avoid buffering issues
    const outStream = fs.openSync(PY_OUT, 'a');
    const errStream = fs.openSync(PY_ERR, 'a');

    const pythonProcess = spawn(pythonExe, [guiPath], {
      detached: true,
      stdio: ['ignore', outStream, errStream]
    });

    // Attach listeners to capture spawn errors or exit codes for debugging
    pythonProcess.on('error', (e) => {
      try { fs.appendFileSync(LOGFILE, `Python spawn error: ${e && e.message}\n`); } catch (e) {}
      console.error('Python spawn error:', e);
    });

    pythonProcess.on('exit', (code, signal) => {
      try { fs.appendFileSync(LOGFILE, `Python exited: code=${code} signal=${signal}\n`); } catch (e) {}
      console.log(`Python process exited with code=${code} signal=${signal}`);
    });

    // Detach so the child can continue if the server restarts; unref to allow server to exit independently
    pythonProcess.unref();

    fs.appendFileSync(LOGFILE, `Spawned python pid=${pythonProcess.pid} out=${PY_OUT} err=${PY_ERR}\n`);

    // Immediately return that the process was spawned and provide log file paths
    res.json({ message: "Launched Python GUI process", pid: pythonProcess.pid, stdout_log: PY_OUT, stderr_log: PY_ERR });

    // Additionally, monitor the stdout/stderr files for a readiness marker asynchronously
    // (no blocking response required). If desired, a separate health-check endpoint can read these logs.
  } catch (err) {
    console.error('Unhandled exception in /api/open-webcam:', err);
    res.status(500).json({ error: 'Internal server error', details: err.stack });
  }
});


// MongoDB connection
mongoose
  .connect(process.env.MONGO_URI || "mongodb://localhost:27017/sign2voice")
  .then(() => console.log("✅ MongoDB connected successfully"))
  .catch((err) => {
    // Do not exit the process if MongoDB is not available; run in degraded mode.
    console.error("❌ MongoDB connection error:", err);
    console.warn("Continuing without MongoDB. Some features (persisting sentences) will be disabled.");
  });

// Health endpoint for readiness checks
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', env: process.env.NODE_ENV || 'development' });
});

// Error handling
app.use((err, req, res, next) => {
  console.error("Unhandled error:", err);
  res.status(500).json({ error: "Internal server error" });
});

// 404 handler
app.use("*", (req, res) => {
  res.status(404).json({ error: "Route not found" });
});

const PORT = process.env.PORT || 5000;
app.listen(PORT, () => {
  console.log(`🚀 Server running on port ${PORT}`);
  console.log(`📊 Health check: http://localhost:${PORT}/api/health`);
});
