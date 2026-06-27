import { useEffect, useState } from "react";

const STEPS = [
  {
    icon: "ti-world-www",
    title: "Enter your URL",
    text: "Paste the address of a website you own. The auditor only crawls sites you're authorised to test — keep the delay polite.",
  },
  {
    icon: "ti-radar-2",
    title: "We crawl politely",
    text: "A rate-limited crawler visits your pages one by one and obeys robots.txt, so your server is never hammered.",
  },
  {
    icon: "ti-checklist",
    title: "We run the checks",
    text: "Titles & meta descriptions, broken links, image alt text, page speed, schema markup, and sitemap / robots.txt health.",
  },
  {
    icon: "ti-report-analytics",
    title: "Review your report",
    text: "Summary cards, findings grouped by severity, and a full HTML report — everything in one premium view.",
  },
];

export default function Tutorial({ open, onClose }) {
  const [step, setStep] = useState(0);

  useEffect(() => {
    if (open) setStep(0);
  }, [open]);

  useEffect(() => {
    if (!open) return;
    function onKey(e) {
      if (e.key === "Escape") onClose();
      else if (e.key === "ArrowRight") setStep((s) => Math.min(s + 1, STEPS.length - 1));
      else if (e.key === "ArrowLeft") setStep((s) => Math.max(s - 1, 0));
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;

  const s = STEPS[step];
  const isLast = step === STEPS.length - 1;

  return (
    <div
      className="tut-overlay"
      role="dialog"
      aria-modal="true"
      aria-label="How the SEO audit works"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="glass tut">
        <button className="icon-btn tut-close" aria-label="Close tutorial" onClick={onClose}>
          <i className="ti ti-x" />
        </button>

        <div className="tut-prog" aria-hidden="true">
          {STEPS.map((_, i) => (
            <span key={i} className={i <= step ? "fill" : ""} />
          ))}
        </div>

        <div className="tut-body" key={step}>
          <div className="tut-orb"><i className={`ti ${s.icon}`} /></div>
          <h3>{s.title}</h3>
          <p>{s.text}</p>
        </div>

        <div className="tut-foot">
          <button
            className="btn btn-ghost"
            onClick={onClose}
            style={{ visibility: isLast ? "hidden" : "visible" }}
          >
            Skip
          </button>

          <span className="tut-step-num">{step + 1} / {STEPS.length}</span>

          <div style={{ display: "flex", gap: 10 }}>
            {step > 0 && (
              <button className="btn btn-glass" onClick={() => setStep(step - 1)}>
                <i className="ti ti-arrow-left" /> Back
              </button>
            )}
            <button
              className="btn btn-primary"
              onClick={() => (isLast ? onClose() : setStep(step + 1))}
            >
              {isLast ? (
                <><i className="ti ti-rocket" /> Start auditing</>
              ) : (
                <>Next <i className="ti ti-arrow-right" /></>
              )}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
