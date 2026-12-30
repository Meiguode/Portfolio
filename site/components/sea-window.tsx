"use client";
import { useEffect, useState, type CSSProperties } from "react";

// offshore/outputs/screening_scorecard_monthly.csv (share_valid_starts, %)
const data = {
  "1.0": [49.9, 32.1, 21.1, 11.8, 5.9, 0.9, 0.2, 0.2, 2.2, 14.8, 32.0, 47.8],
  "1.5": [97.8, 99.4, 96.1, 92.8, 83.0, 61.6, 43.6, 46.9, 73.1, 91.8, 97.5, 98.5],
  "2.0": [99.7, 100, 100, 100, 99.5, 95.5, 96.7, 91.2, 97.8, 99.6, 100, 99.7],
};
type Limit = keyof typeof data;
const months = "January February March April May June July August September October November December".split(" ");

// A repeating wave twice as wide as the frame, so sliding it by half loops cleanly.
const wave = (y: number, h: number) =>
  `M0 ${y}` + Array.from({ length: 8 }, () => `q50 ${-h} 100 0t100 0`).join("") + "V320H0Z";

export function SeaWindow() {
  const [month, setMonth] = useState(0);
  const [limit, setLimit] = useState<Limit>("1.5");
  const [playing, setPlaying] = useState(false);

  useEffect(() => {
    setPlaying(!matchMedia("(prefers-reduced-motion: reduce)").matches);
  }, []);
  useEffect(() => {
    if (!playing) return;
    const t = setInterval(() => setMonth((m) => (m + 1) % 12), 1800);
    return () => clearInterval(t);
  }, [playing]);

  const share = data[limit][month];
  const rough = 1 - share / 100;

  return (
    <figure className="sea" style={{ "--rough": rough } as CSSProperties}>
      <div className="sea-view">
        <div className="sea-storm" />
        <div className="sea-sun" />
        <p className="sea-read" aria-live={playing ? "off" : "polite"}>
          <strong>{share.toFixed(share < 10 ? 1 : 0)}%</strong>
          <span>of {months[month]} start times open a 72 hour weather window</span>
        </p>
        <svg viewBox="0 0 800 320" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
          <g className="swell s1"><path d={wave(190, 70)} /></g>
          <g className="rig">
            <path className="leg" d="M352 60V290M400 40V290M448 60V290" />
            <path className="hull" d="M322 178h156l-16 34H338z" />
            <path className="house" d="M356 150h44v28h-44z" />
            <path className="leg" d="M400 178l66-70" />
          </g>
          <g className="swell s2"><path d={wave(225, 60)} /></g>
          <g className="swell s3"><path d={wave(265, 44)} /></g>
        </svg>
      </div>
      <div className="sea-controls">
        <div className="sea-months" role="group" aria-label="Month">
          {months.map((name, i) => (
            <button key={name} type="button" aria-pressed={i === month} aria-label={name}
              onClick={() => { setPlaying(false); setMonth(i); }}>
              <i style={{ transform: `scaleY(${Math.max(data[limit][i] / 100, 0.04)})` }} />
              <span>{name[0]}</span>
            </button>
          ))}
        </div>
        <div className="sea-row">
          <div className="sea-limit" role="group" aria-label="Highest wave allowed">
            <span>Wave limit</span>
            {(Object.keys(data) as Limit[]).map((l) => (
              <button key={l} type="button" aria-pressed={l === limit} onClick={() => setLimit(l)}>{l} m</button>
            ))}
          </div>
          <button type="button" className="sea-play" onClick={() => setPlaying(!playing)}>
            {playing ? "Pause the year" : "Play the year"}
          </button>
        </div>
      </div>
      <figcaption>
        ERA5 reanalysis at 4.0°N 7.5°E, 1990 to 2025. Wind limit 12.9 m/s. Limits are assumed and this is a screening study.
      </figcaption>
    </figure>
  );
}
