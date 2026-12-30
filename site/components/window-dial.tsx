"use client";
import { useState } from "react";

const share = [97.8, 99.4, 96.1, 92.8, 83.0, 61.6, 43.6, 46.9, 73.1, 91.8, 97.5, 98.5];
const months = "January February March April May June July August September October November December".split(" ");

export function WindowDial() {
  const [m, setM] = useState(6);
  return (
    <div className="dial">
      <h3>Pick a month</h3>
      <input type="range" min={0} max={11} value={m} aria-label="Month" aria-valuetext={months[m]} onChange={(e) => setM(Number(e.target.value))} />
      <strong>{Math.round(share[m])}%</strong>
      <p>Share of start times in {months[m]} that open a 72 hour weather window, using assumed limits of 1.5 m waves and 12.9 m/s wind.</p>
    </div>
  );
}
