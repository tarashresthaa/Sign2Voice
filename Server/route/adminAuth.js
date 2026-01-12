import express from "express";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import fs from "fs";
import path from "path";
import Admin from "../model/Admin.js";

const router = express.Router();
const JWT_SECRET = process.env.JWT_SECRET || "secret";

// Admin Login
router.post("/login", async (req, res) => {
  // Append login attempt to debug log (non-blocking)
  try {
    const LOG_DIR = path.resolve(process.cwd(), "logs");
    try { fs.mkdirSync(LOG_DIR, { recursive: true }); } catch (e) {}
    const logFile = path.resolve(LOG_DIR, "admin_auth.log");
    fs.appendFileSync(logFile, `[${new Date().toISOString()}] Login attempt: ${JSON.stringify(req.body)}\n`);
  } catch (e) {
    console.error("Could not write admin login debug log:", e && e.message);
  }

  console.log("Admin login attempt:", { body: req.body });

  try {
    const { email, password } = req.body;

    const admin = await Admin.findOne({ email });
    if (!admin) return res.status(400).json({ message: "Invalid credentials" });

    const isMatch = await admin.comparePassword(password);
    if (!isMatch) return res.status(400).json({ message: "Invalid credentials" });

    const token = jwt.sign({ id: admin._id, role: admin.role }, JWT_SECRET, { expiresIn: "7d" });
    res.json({ token, admin: { id: admin._id, email: admin.email, role: admin.role } });
  } catch (err) {
    console.error("Admin login error:", err && err.stack);
    try {
      const LOG_DIR = path.resolve(process.cwd(), "logs");
      const logFile = path.resolve(LOG_DIR, "admin_auth.log");
      fs.appendFileSync(logFile, `[${new Date().toISOString()}] Login error: ${err && err.stack}\n`);
    } catch (e) {}
    res.status(500).json({ message: "Internal server error" });
  }
});

export default router;
