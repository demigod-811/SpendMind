// Small input guards. They also stop NoSQL-operator injection
// (e.g. { "email": { "$gt": "" } }) by insisting on plain strings.

export const isString = (v) => typeof v === "string";

export const isEmail = (v) =>
  isString(v) && v.length <= 254 && /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v);

export const isMonth = (v) => isString(v) && /^\d{4}-(0[1-9]|1[0-2])$/.test(v);

export const isIsoDate = (v) => {
  if (!isString(v) || !/^\d{4}-\d{2}-\d{2}$/.test(v)) return false;
  const d = new Date(`${v}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === v;
};

export const toPositiveInt = (v, fallback, max = 1000) => {
  const n = Number.parseInt(v, 10);
  if (!Number.isFinite(n) || n < 1) return fallback;
  return Math.min(n, max);
};
