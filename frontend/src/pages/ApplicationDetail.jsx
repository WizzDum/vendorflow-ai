import { useEffect, useState } from "react";
import { api, when } from "../api.js";
import { SECTIONS, DOCS } from "./NewVendor.jsx";

const FIELD_LABELS = {
  PAN: "PAN",
  GSTIN: "GSTIN",
  CIN: "CIN",
  IFSC: "IFSC",
};

const STATUS_LABELS = {
  EXTRACTED: "Text extracted",
  OCR_EXTRACTED: "OCR extracted",
  OCR_NO_TEXT: "No readable text",
  OCR_FAILED: "OCR failed",
  PROCESSING_ERROR: "Processing error",
  UNREADABLE: "Unreadable document",
  EMPTY_PDF: "Empty PDF",
  FILE_NOT_FOUND: "File not found",
};

// Keyed on workflow status only, never on the risk score
const DECISION_MESSAGES = {
  APPROVED: "This application has been approved by a reviewer.",
  REJECTED: "This application has been rejected by a reviewer.",
};

function ExtractionPanel({ extraction }) {
  if (!extraction) {
    return (
      <p className="muted">
        Extraction information is not available for this document.
      </p>
    );
  }

  const hasWarnings = extraction.warnings?.length > 0;
  const fields = extraction.fields || {};
  const hasCandidates = Object.values(fields).some(
    (values) => values?.length > 0
  );

  return (
    <div className="extraction-panel">
      <div className="extraction-heading">
        <strong>Document extraction</strong>
        <span
          className={`status-pill ${
            hasWarnings ? "status-warning" : "status-success"
          }`}
        >
          {STATUS_LABELS[extraction.status] || extraction.status}
        </span>
      </div>

      <div className="extraction-meta">
        <span>
          Method: {extraction.extraction_method || "Not available"}
        </span>
        <span>Pages: {extraction.page_count ?? 0}</span>
        <span>Characters: {extraction.character_count ?? 0}</span>
      </div>

      <h4>Identifier candidates</h4>

      {hasCandidates ? (
        <dl className="candidate-list">
          {Object.entries(FIELD_LABELS).map(([key, label]) => {
            const values = fields[key] || [];

            return (
              <div key={key}>
                <dt>{label}</dt>
                <dd>
                  {values.length
                    ? values.join(", ")
                    : "No candidate detected"}
                </dd>
              </div>
            );
          })}
        </dl>
      ) : (
        <p className="muted">
          No identifier candidates were extracted.
        </p>
      )}

      {hasWarnings && (
        <div className="review-warning" role="note">
          <strong>Manual review required</strong>
          <ul>
            {extraction.warnings.map((warning, index) => (
              <li key={index}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      {!hasWarnings && extraction.status === "EXTRACTED" && (
        <p className="extraction-note">
          Text extraction completed. This does not establish document
          authenticity or verify the extracted information.
        </p>
      )}

      {!hasWarnings && extraction.status === "OCR_EXTRACTED" && (
        <p className="extraction-note">
          OCR completed. Extracted values still require independent review.
        </p>
      )}
    </div>
  );
}


function VerificationPanel({ verification }) {
  if (!verification || Object.keys(verification).length === 0) {
    return (
      <section>
        <h2>Document verification</h2>
        <p className="muted">Verification results are not available.</p>
      </section>
    );
  }

  const descriptions = {
    MATCH: "Submitted value matches an extracted candidate.",
    MISMATCH: "Submitted value differs from the extracted candidate(s).",
    NOT_FOUND: "No matching identifier was found in the uploaded documents.",
    NOT_PROVIDED: "No value was provided in the application form.",
    AMBIGUOUS: "Multiple candidates were found. Manual review is required.",
  };

  return (
    <section>
      <h2>Document verification</h2>
      <p className="muted">
        These results compare application details with identifiers extracted
        from uploaded documents. They do not establish document authenticity
        or independently verify the business.
      </p>

      <div className="verification-list">
        {Object.entries(verification).map(([key, result]) => {
          const status = result.status || "UNKNOWN";
          const needsReview = status !== "MATCH";

          return (
            <article className="verification-card" key={key}>
              <div className="verification-heading">
                <strong>{key}</strong>
                <span className={`status-pill ${
                  needsReview ? "status-warning" : "status-success"
                }`}>
                  {status.replaceAll("_", " ")}
                </span>
              </div>

              <p className="verification-description">
                {descriptions[status] || "Status requires review."}
              </p>

              <dl className="verification-details">
                <div>
                  <dt>Submitted value</dt>
                  <dd>{result.submitted || "Not provided"}</dd>
                </div>
                <div>
                  <dt>Extracted candidate(s)</dt>
                  <dd>
                    {result.candidates?.length
                      ? result.candidates.join(", ")
                      : "None detected"}
                  </dd>
                </div>
                <div>
                  <dt>Candidate count</dt>
                  <dd>{result.candidate_count ?? 0}</dd>
                </div>
              </dl>

              {needsReview && (
                <p className="verification-review">
                  Manual review recommended.
                </p>
              )}
            </article>
          );
        })}
      </div>
    </section>
  );
}



function RiskAssessmentPanel({ assessment }) {
  if (!assessment) {
    return (
      <section className="risk-panel">
        <h2>Vendor risk assessment</h2>
        <p className="muted">Risk assessment is not available.</p>
      </section>
    );
  }

  const level = assessment.level || "UNKNOWN";
  const score = assessment.score ?? 0;

  return (
    <section className="risk-panel">
      <h2>Vendor risk assessment</h2>

      <div className="risk-summary">
        <div>
          <span className="muted">Preliminary risk score</span>
          <strong className="risk-score">{score}/100</strong>
        </div>
        <span className={`status-pill risk-${level.toLowerCase()}`}>
          {level}
        </span>
      </div>

      <p>
        {assessment.manual_review_required
          ? "Manual review is required based on the available evidence."
          : "No scored risk factors or evidence gaps were detected."}
      </p>

      <h3>Risk factors</h3>
      {assessment.factors?.length ? (
        <ul>
          {assessment.factors.map((factor, index) => (
            <li key={`${factor.identifier}-${index}`}>
              <strong>{factor.identifier}</strong>
              {" — "}
              +{factor.points} points: {factor.reason}
            </li>
          ))}
        </ul>
      ) : (
        <p className="muted">No scored risk factors detected.</p>
      )}

      <h3>Evidence gaps</h3>
      {assessment.evidence_gaps?.length ? (
        <ul>
          {assessment.evidence_gaps.map((gap, index) => (
            <li key={index}>{gap}</li>
          ))}
        </ul>
      ) : (
        <p className="muted">No evidence gaps detected.</p>
      )}

      <p className="muted">
        {assessment.disclaimer}
      </p>
    </section>
  );
}


function ReviewPanel({ application, onUpdated }) {
  const [reviewer, setReviewer] = useState(application.review?.reviewer_name || "");
  const [remarks, setRemarks] = useState("");
  const [acknowledge, setAcknowledge] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const status = application.status;
  const { blockers = [], exceptions = [] } = application.approval || {};

  const canStart = ["SUBMITTED", "MORE_INFO_REQUIRED"].includes(status);
  const canDecide = status === "UNDER_REVIEW";
  const isFinal = ["APPROVED", "REJECTED"].includes(status);

  async function submit(action) {
    setError("");
    setMessage("");

    if (!reviewer.trim()) {
      setError("Enter the reviewer name.");
      return;
    }

    if (action !== "START_REVIEW" && !remarks.trim()) {
      setError("Remarks are required for this action.");
      return;
    }

    if (action === "APPROVE" && exceptions.length > 0 && !acknowledge) {
      setError("Acknowledge the unresolved exceptions before approving.");
      return;
    }

    setBusy(true);

    try {
      const updated = await api(`/applications/${application.id}/review`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          action,
          reviewer_name: reviewer.trim(),
          remarks: remarks.trim(),
          acknowledge_exceptions: acknowledge,
        }),
      });

      onUpdated(updated);
      setRemarks("");
      setAcknowledge(false);
      setMessage("Review action completed successfully.");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="review-panel">
      <h2>Manual review</h2>

      <p className="muted">
        Current status: <strong>{status.replaceAll("_", " ")}</strong>
      </p>

      <p className="muted">
        Reviewer name is manually entered and is not an authenticated identity.
      </p>

      <label>
        Reviewer name
        <input
          value={reviewer}
          onChange={(e) => setReviewer(e.target.value)}
          maxLength={100}
          disabled={busy || isFinal}
          placeholder="Enter reviewer name"
        />
      </label>

      {canDecide && (
        <>
          <label>
            Review remarks
            <textarea
              value={remarks}
              onChange={(e) => setRemarks(e.target.value)}
              maxLength={1000}
              rows={4}
              disabled={busy}
              placeholder="Record the reason for your decision or information request"
            />
          </label>

          {blockers.length > 0 && (
            <div className="review-warning" role="note">
              <strong>Approval is blocked</strong>
              <ul>{blockers.map((item) => <li key={item}>{item}</li>)}</ul>
              <p>This cannot be overridden. Request information or reject.</p>
            </div>
          )}

          {exceptions.length > 0 && (
            <div className="review-warning" role="note">
              <strong>Unresolved exceptions (acknowledgement and remarks needed to approve)</strong>
              <ul>{exceptions.map((item) => <li key={item}>{item}</li>)}</ul>
            </div>
          )}

          {blockers.length === 0 && exceptions.length > 0 && (
            <label className="review-checkbox">
              <input
                type="checkbox"
                checked={acknowledge}
                onChange={(e) => setAcknowledge(e.target.checked)}
                disabled={busy}
              />
              I have reviewed these exceptions and accept responsibility for approving.
            </label>
          )}

          <div className="review-actions">
            <button disabled={busy} onClick={() => submit("REQUEST_INFO")}>
              Request information
            </button>
            <button disabled={busy || blockers.length > 0} onClick={() => submit("APPROVE")}>
              Approve
            </button>
            <button
              className="plain"
              disabled={busy}
              onClick={() => submit("REJECT")}
            >
              Reject
            </button>
          </div>
        </>
      )}

      {canStart && (
        <button disabled={busy} onClick={() => submit("START_REVIEW")}>
          Start review
        </button>
      )}

      {isFinal && (
        <p className="muted">
          This application has received a final decision. No further review actions are available.
        </p>
      )}

      {application.review?.review_started_at && (
        <p className="muted">
          Review started: {when(application.review.review_started_at)}
        </p>
      )}

      {application.review?.reviewed_at && (
        <p className="muted">
          Decision recorded: {when(application.review.reviewed_at)}
        </p>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      {message && <p role="status">{message}</p>}
    </section>
  );
}

export default function ApplicationDetail({ id }) {
  const [a, setA] = useState();
  const [error, setError] = useState("");

  useEffect(() => {
    setA(undefined);
    setError("");

    api(`/applications/${id}`)
      .then(setA)
      .catch((e) => setError(e.message));
  }, [id]);

  if (error) {
    return <p className="error" role="alert">{error}</p>;
  }

  if (!a) {
    return <p>Loading…</p>;
  }

  return (
    <>
      <h1>{a.legal_name}</h1>

      <p>
        {a.id} <span className="badge">{a.status}</span>
      </p>

      <p className="muted">
        {DECISION_MESSAGES[a.status] || "No approval decision has been made."}{" "}
        Risk assessment is preliminary and does not establish document
        authenticity or vendor legitimacy.
      </p>

      {Object.entries(SECTIONS).map(([title, fields]) => (
        <section key={title}>
          <h2>{title}</h2>
          <dl>
            {Object.entries(fields).map(([key, label]) => (
              <div key={key}>
                <dt>{label}</dt>
                <dd>{a.data[key] || "Not provided"}</dd>
              </div>
            ))}
          </dl>
        </section>
      ))}

      <VerificationPanel verification={a.verification} />
      <RiskAssessmentPanel assessment={a.risk_assessment} />
      <ReviewPanel application={a} onUpdated={setA} />
      <section>
        <h2>Documents</h2>

        {Object.entries(DOCS).map(([key, label]) => {
          const documents = a.documents.filter(
            (document) => document.doc_type === key
          );

          return (
            <div className="document-section" key={key}>
              <h3>{label}</h3>

              {documents.length === 0 ? (
                <p className="muted">Not attached</p>
              ) : (
                documents.map((document) => (
                  <article className="document-card" key={document.id}>
                    <div className="document-title">
                      <a href={`/api/documents/${document.id}/file`}>
                        {document.name}
                      </a>
                      <span className="muted">
                        {(document.size / 1024).toFixed(1)} KB
                      </span>
                    </div>

                    <ExtractionPanel extraction={document.extraction} />
                  </article>
                ))
              )}
            </div>
          );
        })}
      </section>

      <section>
        <h2>History</h2>
        <ul>
          {a.audit.map((event, index) => (
            <li key={index}>
              {when(event.at)}: {event.action}
            </li>
          ))}
        </ul>
      </section>
    </>
  );
}
