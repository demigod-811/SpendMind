import jwt from "jsonwebtoken";
import User from "../models/User.js";
import { isString, isEmail } from "../utils/validate.js";

const signToken = (id) =>
  jwt.sign({ id }, process.env.JWT_SECRET, { expiresIn: "30d" });

const serverError = (res, err, where) => {
  console.error(`${where} failed:`, err);
  return res.status(500).json({ message: "Something went wrong. Please try again." });
};

export const signup = async (req, res) => {
  try {
    const { name, email, password, monthly_budget, monthly_income, currency } = req.body || {};

    if (!isString(name) || !name.trim() || name.length > 80)
      return res.status(400).json({ message: "Please enter your name." });
    if (!isEmail(email))
      return res.status(400).json({ message: "Please enter a valid email address." });
    if (!isString(password) || password.length < 6 || password.length > 128)
      return res.status(400).json({ message: "Password must be 6–128 characters." });

    const normalisedEmail = email.trim().toLowerCase();
    const exists = await User.findOne({ email: normalisedEmail });
    if (exists) return res.status(400).json({ message: "Email already registered" });

    const user = await User.create({
      name,
      email: normalisedEmail,
      password,
      monthly_budget: monthly_budget || 30000,
      monthly_income: monthly_income || 60000,
      currency: isString(currency) ? currency : "INR",
    });

    const token = signToken(user._id);
    res.status(201).json({ token, user });
  } catch (err) {
    if (err.name === "ValidationError")
      return res.status(400).json({ message: "Some of the details you entered are invalid." });
    serverError(res, err, "Signup");
  }
};

export const login = async (req, res) => {
  try {
    const { email, password } = req.body || {};
    if (!isEmail(email) || !isString(password))
      return res.status(401).json({ message: "Invalid email or password" });

    const user = await User.findOne({ email: email.trim().toLowerCase() });
    if (!user || !(await user.comparePassword(password)))
      return res.status(401).json({ message: "Invalid email or password" });

    const token = signToken(user._id);
    res.json({ token, user });
  } catch (err) {
    serverError(res, err, "Login");
  }
};

export const getMe = async (req, res) => {
  res.json(req.user);
};

export const updateSettings = async (req, res) => {
  try {
    const allowed = ["monthly_budget", "monthly_income", "currency", "category_budgets", "name"];
    const updates = {};
    allowed.forEach((f) => { if (req.body?.[f] !== undefined) updates[f] = req.body[f]; });

    const user = await User.findByIdAndUpdate(req.user._id, updates, {
      new: true,
      runValidators: true,
    });
    res.json(user);
  } catch (err) {
    if (err.name === "ValidationError" || err.name === "CastError")
      return res.status(400).json({ message: "Some of the details you entered are invalid." });
    serverError(res, err, "Update settings");
  }
};
