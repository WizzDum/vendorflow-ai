import { useState } from "react";
import { api } from "../api.js";

export const SECTIONS = {
  Company: { legal_name: "Legal company name", trade_name: "Trade name", registration_number: "CIN", business_category: "Business category", address: "Registered address" },
  Contact: { contact_name: "Contact person", email: "Business email", phone: "Phone" },
  Tax: { gstin: "GSTIN", pan: "PAN", tax_registration_type: "Tax registration type" },
  Banking: { account_holder: "Account holder name", bank_name: "Bank name", account_number: "Account number", ifsc: "IFSC" },
};
export const DOCS = { registration: "Company registration certificate", tax: "Tax registration certificate", bank: "Bank proof or cancelled cheque", other: "Other compliance document" };
const mask = (k, v) => ["pan", "gstin", "account_number"].includes(k) && v.length > 4 ? "X".repeat(v.length - 4) + v.slice(-4) : v;

export default function NewVendor() {
  const [values, setValues] = useState({});
  const [files, setFiles] = useState({});
  const [review, setReview] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function submit() {
    setBusy(true); setError("");
    const body = new FormData();
    body.append("data", JSON.stringify(values));
    Object.entries(files).forEach(([k, f]) => f && body.append(k, f));
    try { location.hash = `#/app/${(await api("/applications", { method: "POST", body })).id}`; }
    catch (e) { setError(e.message); setBusy(false); }
  }

  return (
    <>
      <h1>{review ? "Review submission" : "New vendor"}</h1>
      <p className="muted">Indian vendors only. You can submit with gaps; they stay on record for review.</p>
      {/* kept mounted while reviewing so chosen files stay visible on return */}
      <form hidden={review} onSubmit={(e) => { e.preventDefault(); setReview(true); }}>
        {Object.entries(SECTIONS).map(([title, fields]) => (
          <fieldset key={title}><legend>{title}</legend>
            {Object.entries(fields).map(([k, label]) => (
              <label key={k}>{label}{k === "legal_name" && " (required)"}
                <input required={k === "legal_name"} value={values[k] || ""} onChange={(e) => setValues({ ...values, [k]: e.target.value })} />
              </label>
            ))}
          </fieldset>
        ))}
        <fieldset><legend>Documents (PDF, JPG or PNG, up to 5 MB each)</legend>
          {Object.entries(DOCS).map(([k, label]) => (
            <label key={k}>{label}<input type="file" name={k} accept=".pdf,.jpg,.jpeg,.png" onChange={(e) => setFiles({ ...files, [k]: e.target.files[0] })} /></label>
          ))}
        </fieldset>
        <button>Review submission</button>
      </form>
      {review && (
        <>
          <dl>
            {Object.values(SECTIONS).flatMap(Object.entries).map(([k, label]) => (
              <div key={k}><dt>{label}</dt><dd>{mask(k, values[k] || "") || "Not provided"}</dd></div>
            ))}
            {Object.entries(DOCS).map(([k, label]) => <div key={k}><dt>{label}</dt><dd>{files[k]?.name || "Not attached"}</dd></div>)}
          </dl>
          {error && <p className="error" role="alert">{error}</p>}
          <button className="plain" onClick={() => setReview(false)}>Edit</button>{" "}
          <button onClick={submit} disabled={busy}>{busy ? "Submitting…" : "Submit application"}</button>
        </>
      )}
    </>
  );
}
