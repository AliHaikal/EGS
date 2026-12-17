import React, { useEffect, useRef, useState } from "react";

const reduced = () => typeof window !== "undefined" && window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Headline whose letters rise in one after another. Plain text stays readable for screen readers. */
export function SplitText({ text, as: Tag = "span", delay = 0.03 }) {
  let n = 0;
  return (
    <Tag aria-label={text} className="split">
      {text.split(" ").map((word, w, arr) => (
        <React.Fragment key={w}>
          <span className="split-word" aria-hidden="true">
            {Array.from(word).map((ch) => <span key={n} className="split-ch" style={{ animationDelay: `${n++ * delay}s` }}>{ch}</span>)}
          </span>
          {w < arr.length - 1 ? " " : null}
        </React.Fragment>
      ))}
    </Tag>
  );
}

/** Text with a light band sweeping across it. */
export function ShinyText({ children }) { return <span className="shiny">{children}</span>; }

/** Number that counts up when it scrolls into view. */
export function CountUp({ to, prefix = "", suffix = "", duration = 1200 }) {
  const ref = useRef(null);
  const [n, setN] = useState(reduced() ? to : 0);
  useEffect(() => {
    if (reduced()) { setN(to); return undefined; }
    let raf; let start;
    const run = () => {
      const tick = (t) => {
        start = start || t;
        const p = Math.min((t - start) / duration, 1);
        setN(Math.round(to * (1 - Math.pow(1 - p, 3))));
        if (p < 1) raf = requestAnimationFrame(tick);
      };
      raf = requestAnimationFrame(tick);
    };
    const io = new IntersectionObserver(([e]) => { if (e.isIntersecting) { run(); io.disconnect(); } }, { threshold: 0.4 });
    if (ref.current) io.observe(ref.current);
    return () => { io.disconnect(); cancelAnimationFrame(raf); };
  }, [to, duration]);
  return <span ref={ref}>{prefix}{n.toLocaleString()}{suffix}</span>;
}

/** Sets --mx / --my on the element so CSS can draw a light that follows the cursor. */
export function useSpotlight() {
  return {
    onMouseMove: (e) => {
      const r = e.currentTarget.getBoundingClientRect();
      e.currentTarget.style.setProperty("--mx", `${e.clientX - r.left}px`);
      e.currentTarget.style.setProperty("--my", `${e.clientY - r.top}px`);
    },
  };
}

/** Gentle 3D tilt toward the cursor. Spread the result onto the element. */
export function useTilt(max = 6) {
  return {
    onMouseMove: (e) => {
      if (reduced()) return;
      const r = e.currentTarget.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width - 0.5; const y = (e.clientY - r.top) / r.height - 0.5;
      e.currentTarget.style.transform = `perspective(900px) rotateX(${(-y * max).toFixed(2)}deg) rotateY(${(x * max).toFixed(2)}deg) translateY(-4px)`;
    },
    onMouseLeave: (e) => { e.currentTarget.style.transform = ""; },
  };
}

/** Button that leans toward the cursor when it gets close. */
export function Magnetic({ children, strength = 0.25 }) {
  const ref = useRef(null);
  const move = (e) => {
    if (reduced() || !ref.current) return;
    const r = ref.current.getBoundingClientRect();
    ref.current.style.transform = `translate(${(e.clientX - (r.left + r.width / 2)) * strength}px, ${(e.clientY - (r.top + r.height / 2)) * strength}px)`;
  };
  return <span className="magnetic" ref={ref} onMouseMove={move} onMouseLeave={() => { if (ref.current) ref.current.style.transform = ""; }}>{children}</span>;
}
