import { useEffect, useState } from "react";

import { api, when } from "../api.js";

const VERIFICATION_LABELS = {
  ALL_MATCH: "All identifiers matched",
  MISMATCH: "Mismatch detected",
  NEEDS_REVIEW: "Manual review needed",
};

const REVIEW_LABELS = {
  SUBMITTED: "Awaiting reviewer",
  UNDER_REVIEW: "Review in progress",
  MORE_INFO_REQUIRED: "Waiting for additional information",
};

export default function Dashboard() {
  const [state, setState] = useState({});
  const [reviewFilter, setReviewFilter] = useState("ALL");

  useEffect(() => {
    Promise.all([api("/dashboard"), api("/applications")])
      .then(([stats, rows]) => setState({ stats, rows }))
      .catch((e) => setState({ error: e.message }));
  }, []);

  const { stats, rows, error } = state;

  if (error) return <p className="error" role="alert">{error}</p>;
  if (!stats) return <p>Loading…</p>;

  const applications = rows || [];
  const attentionRows = applications.filter((r) =>
    ["SUBMITTED", "UNDER_REVIEW", "MORE_INFO_REQUIRED"].includes(r.status)
  );

  const filteredAttentionRows = attentionRows.filter((r) => {
    if (reviewFilter === "ALL") return true;
    return r.status === reviewFilter;
  });

  const reviewFilters = [
    { value: "ALL", label: "All pending", count: attentionRows.length },
    { value: "SUBMITTED", label: "Awaiting reviewer", count: attentionRows.filter((r) => r.status === "SUBMITTED").length },
    { value: "UNDER_REVIEW", label: "In progress", count: attentionRows.filter((r) => r.status === "UNDER_REVIEW").length },
    { value: "MORE_INFO_REQUIRED", label: "More info required", count: attentionRows.filter((r) => r.status === "MORE_INFO_REQUIRED").length },
  ];

  return (
    <>
      <h1>Dashboard</h1>

      <h2>Application overview</h2>
      <div className="stats">
        {["total", "submitted", "under_review", "more_info_required", "approved", "rejected"].map((k) => (
          <div key={k} className={`stat-${k}`}>
            <b>{stats[k]}</b>
            {k === "under_review"
              ? "Under Review"
              : k === "more_info_required"
                ? "More Info Required"
                : k[0].toUpperCase() + k.slice(1)}
          </div>
        ))}
      </div>

      <h2>Identifier comparison</h2>
      <div className="stats verification-stats">
        <div>
          <b>{stats.all_identifiers_match}</b>
          All identifiers matched
        </div>
        <div>
          <b>{stats.has_mismatch}</b>
          Mismatch detected
        </div>
        <div>
          <b>{stats.needs_manual_review}</b>
          Manual review needed
        </div>
      </div>

      <p className="muted">
        Identifier comparisons are preliminary checks only. A match does not
        establish document authenticity, business legitimacy, or approval.
        Manual review is required before making a decision.
      </p>

      <h2>Review attention</h2>
      <p className="muted">
        Applications below still require action. Workflow status is separate
        from identifier comparison results.
      </p>

      <div className="review-filters" role="group" aria-label="Filter review queue">
        {reviewFilters.map((filter) => (
          <button
            key={filter.value}
            type="button"
            className={reviewFilter === filter.value ? "review-filter active" : "review-filter"}
            aria-pressed={reviewFilter === filter.value}
            onClick={() => setReviewFilter(filter.value)}
          >
            {filter.label} ({filter.count})
          </button>
        ))}
      </div>

      {filteredAttentionRows.length === 0 ? (
        <p>No applications match this review filter.</p>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Vendor</th>
                <th>Next step</th>
                <th>Reviewer</th>
                <th>Review started</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {filteredAttentionRows.map((r) => (
                <tr key={r.id}>
                  <td>{r.legal_name}</td>
                  <td>{REVIEW_LABELS[r.status] || r.status}</td>
                  <td>{r.reviewer_name || "Unassigned"}</td>
                  <td>{r.review_started_at ? when(r.review_started_at) : "Not started"}</td>
                  <td><a href={`#/app/${r.id}`}>Open review</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h2>All applications</h2>

      {applications.length === 0 ? (
        <p>No applications yet. <a href="#/new">Add a vendor</a>.</p>
      ) : (
        <div className="scroll">
          <table>
            <thead>
              <tr>
                <th>Vendor</th>
                <th>Submitted</th>
                <th>Documents</th>
                <th>Identifier comparison</th>
                <th>Reviewer</th>
                <th>Risk</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {applications.map((r) => (
                <tr key={r.id}>
                  <td>{r.legal_name}</td>
                  <td>{when(r.created_at)}</td>
                  <td>{r.document_count}</td>
                  <td>
                    <span className={`verification-badge ${r.verification_status || "NEEDS_REVIEW"}`}>
                      {VERIFICATION_LABELS[r.verification_status] || "Manual review needed"}
                    </span>
                  </td>
                  <td>{r.reviewer_name || "Unassigned"}</td>
                  <td>
                    {r.risk_level ? (
                      <>
                        <span className={`badge risk-${r.risk_level.toLowerCase()}`}>
                          {r.risk_level} · {r.risk_score}/100
                        </span>
                        {r.risk_manual_review_required && (
                          <small className="muted">Manual review required</small>
                        )}
                      </>
                    ) : (
                      <span className="badge">Unavailable</span>
                    )}
                  </td>
                  <td><span className={`badge status-${r.status}`}>{r.status}</span></td>
                  <td><a href={`#/app/${r.id}`}>View</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
