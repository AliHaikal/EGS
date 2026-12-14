import React, { useEffect, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { TOUR } from "../helpContent";

const key = (u) => `egs_tour_done_${u.id}`;
const seen = (u) => { try { return localStorage.getItem(key(u)) === "1"; } catch { return true; } };
const mark = (u) => { try { localStorage.setItem(key(u), "1"); } catch { /* ignore */ } };

/** First-login walkthrough (SRS 3.6). Replay it from the Help page. */
export default function OnboardingTour() {
  const { user } = useAuth();
  const [step, setStep] = useState(0);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setStep(0);
    setOpen(Boolean(user) && !seen(user));
    const replay = () => { setStep(0); setOpen(true); };
    window.addEventListener("egs:replay-tour", replay);
    return () => window.removeEventListener("egs:replay-tour", replay);
  }, [user?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  if (!open || !user) return null;
  const steps = TOUR[user.role] || TOUR.VIEWER;
  const last = step === steps.length - 1;
  const close = () => { mark(user); setOpen(false); };
  return (
    <div className="tour-backdrop" role="dialog" aria-modal="true" aria-label="Welcome tour" data-testid="tour">
      <div className="tour">
        <div className="tour-dots">{steps.map((_, i) => <i key={i} className={i <= step ? "on" : ""} />)}</div>
        <h2 style={{ margin: 0 }}>{steps[step][0]}</h2>
        <p style={{ margin: 0 }} className="muted">{steps[step][1]}</p>
        <div className="row-gap" style={{ justifyContent: "space-between" }}>
          <button className="btn btn-secondary btn-sm" onClick={close}>Skip</button>
          <div className="row-gap">
            {step > 0 && <button className="btn btn-secondary btn-sm" onClick={() => setStep(step - 1)}>Back</button>}
            <button className="btn btn-primary btn-sm" onClick={() => (last ? close() : setStep(step + 1))}>{last ? "Got it" : "Next"}</button>
          </div>
        </div>
      </div>
    </div>
  );
}
