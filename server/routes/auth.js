import { Router } from "express";
import rateLimit from "express-rate-limit";
import { signup, login, getMe, updateSettings } from "../controllers/authController.js";
import auth from "../middleware/auth.js";

const router = Router();

// Slow down password guessing / mass signups from one IP.
const authLimiter = rateLimit({
  windowMs: 15 * 60 * 1000,
  limit: 20,
  standardHeaders: "draft-7",
  legacyHeaders: false,
  message: { message: "Too many attempts. Please try again in a few minutes." },
});

router.post("/signup", authLimiter, signup);
router.post("/login", authLimiter, login);
router.get("/me", auth, getMe);
router.patch("/settings", auth, updateSettings);

export default router;
