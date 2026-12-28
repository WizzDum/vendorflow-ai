export async function api(path, options) {
  let res;
  try { res = await fetch("/api" + path, options); }
  catch { throw new Error("Cannot reach the server. Check that the backend is running."); }
  const body = await res.json().catch(() => null);
  if (!res.ok || body === null)
    throw new Error(body?.detail || "Request failed. Check that the backend is running.");
  return body;
}
export const when = (iso) => new Date(iso).toLocaleString("en-IN");
