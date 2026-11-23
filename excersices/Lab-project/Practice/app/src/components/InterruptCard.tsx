// Renders a paused graph's question: an approval (Approve / Request changes)
// or an input form (Submit / Skip). Sends the decision back via onRespond.

import { useState, type FormEvent } from "react";
import type { ApprovalInterrupt, InputInterrupt, Interrupt, ResumeValue } from "../api";

interface Props {
  interrupt: Interrupt;
  disabled: boolean;
  onRespond: (r: ResumeValue) => void;
}

export function InterruptCard({ interrupt, disabled, onRespond }: Props) {
  return interrupt.kind === "approval" ? (
    <ApprovalCard interrupt={interrupt} disabled={disabled} onRespond={onRespond} />
  ) : (
    <InputCard interrupt={interrupt} disabled={disabled} onRespond={onRespond} />
  );
}

function ApprovalCard({
  interrupt,
  disabled,
  onRespond,
}: {
  interrupt: ApprovalInterrupt;
  disabled: boolean;
  onRespond: (r: ResumeValue) => void;
}) {
  const [rejecting, setRejecting] = useState(false);
  const [feedback, setFeedback] = useState("");

  const submitReject = (e: FormEvent) => {
    e.preventDefault();
    onRespond({ action: "reject", feedback: feedback.trim() });
  };

  return (
    <section className="interrupt" aria-label="Approval needed">
      <div className="interrupt-tag">Needs your approval</div>
      <h3>{interrupt.title}</h3>
      {interrupt.summary && <p className="muted">{interrupt.summary}</p>}
      {interrupt.details.length > 0 && (
        <dl className="details">
          {interrupt.details.map((d) => (
            <div key={d.label} className="details-row">
              <dt>{d.label}</dt>
              <dd>{d.value}</dd>
            </div>
          ))}
        </dl>
      )}
      {interrupt.total && (
        <div className="total">
          <span>Total</span>
          <strong>{interrupt.total}</strong>
        </div>
      )}
      {interrupt.payload !== undefined && (
        <details className="raw">
          <summary>Approval payload (what will be booked)</summary>
          <pre>{JSON.stringify(interrupt.payload, null, 2)}</pre>
        </details>
      )}

      {!rejecting ? (
        <div className="actions">
          <button className="btn primary" disabled={disabled} onClick={() => onRespond({ action: "approve" })}>
            Approve
          </button>
          <button className="btn" disabled={disabled} onClick={() => setRejecting(true)}>
            Request changes
          </button>
        </div>
      ) : (
        <form className="reject-form" onSubmit={submitReject}>
          <label htmlFor="feedback">What should change?</label>
          <textarea
            id="feedback"
            rows={2}
            autoFocus
            value={feedback}
            placeholder="e.g. find something cheaper, or move it to January"
            onChange={(e) => setFeedback(e.target.value)}
          />
          <div className="actions">
            <button type="submit" className="btn primary" disabled={disabled}>
              Send feedback
            </button>
            <button type="button" className="btn" onClick={() => setRejecting(false)}>
              Back
            </button>
          </div>
        </form>
      )}
    </section>
  );
}

function InputCard({
  interrupt,
  disabled,
  onRespond,
}: {
  interrupt: InputInterrupt;
  disabled: boolean;
  onRespond: (r: ResumeValue) => void;
}) {
  const [values, setValues] = useState<Record<string, string>>(() =>
    Object.fromEntries(
      interrupt.fields.map((f) => [f.name, f.type === "select" && f.options?.length ? f.options[0] : ""]),
    ),
  );

  const submit = (e: FormEvent) => {
    e.preventDefault();
    onRespond({ action: "submit", values });
  };

  return (
    <section className="interrupt" aria-label="Information needed">
      <div className="interrupt-tag">Needs your input</div>
      <h3>{interrupt.title}</h3>
      {interrupt.prompt && <p className="muted">{interrupt.prompt}</p>}
      <form className="input-form" onSubmit={submit}>
        {interrupt.fields.map((f) => (
          <label key={f.name} className="field">
            <span>{f.label}</span>
            {f.type === "select" ? (
              <select value={values[f.name]} onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}>
                {(f.options ?? []).map((o) => (
                  <option key={o}>{o}</option>
                ))}
              </select>
            ) : (
              <input
                type="text"
                value={values[f.name]}
                placeholder={f.placeholder}
                onChange={(e) => setValues({ ...values, [f.name]: e.target.value })}
              />
            )}
          </label>
        ))}
        <div className="actions">
          <button type="submit" className="btn primary" disabled={disabled}>
            Save
          </button>
          {interrupt.allow_skip && (
            <button type="button" className="btn" disabled={disabled} onClick={() => onRespond({ action: "skip" })}>
              Skip
            </button>
          )}
        </div>
      </form>
    </section>
  );
}
