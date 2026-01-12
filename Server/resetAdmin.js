import mongoose from "mongoose";
import dotenv from "dotenv";
import Admin from "./model/Admin.js";

dotenv.config();

const [,, emailArg, passwordArg] = process.argv;
const email = emailArg || "superadmin@gmail.com";
const password = passwordArg || "SuperAdmin1$";

(async () => {
  try {
    await mongoose.connect(process.env.MONGO_URI || "mongodb://localhost:27017/sign2voice");
    console.log("✅ MongoDB connected");

    const admin = await Admin.findOne({ email });
    if (!admin) {
      console.log(`No admin found with email=${email}. Creating new admin.`);
      const newAdmin = new Admin({ email, password, role: "admin" });
      await newAdmin.save();
      console.log(`Created admin ${email} with password ${password}`);
    } else {
      admin.password = password;
      await admin.save();
      console.log(`Updated password for admin ${email}`);
    }

    process.exit(0);
  } catch (err) {
    console.error(err);
    process.exit(1);
  }
})();
