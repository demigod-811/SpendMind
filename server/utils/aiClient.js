import axios from "axios";

// Axios instance for the FastAPI engine. Created per call so env changes
// (and tests) are picked up; sends the shared key when one is configured.
export const AI = () =>
  axios.create({
    baseURL: process.env.AI_ENGINE_URL || "http://localhost:8000",
    timeout: 15000,
    headers: process.env.AI_ENGINE_API_KEY ? { "X-API-Key": process.env.AI_ENGINE_API_KEY } : {},
  });
