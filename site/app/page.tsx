import Link from "next/link";
import { SeaWindow } from "@/components/sea-window";
import { projects } from "@/data/projects";
import "./home.css";

const rmse = [
  { name: "Theil Sen", value: 21.91 },
  { name: "Least squares", value: 24.11 },
  { name: "Gradient boosting", value: 28.36 },
];
const toolkit = [
  ["Remote sensing and GIS", "Google Earth Engine, QGIS, ArcMap, ENVI"],
  ["Code and modelling", "Python, R, MATLAB, machine learning"],
  ["Lab and field", "Soil carbon, wet chemistry, water quality testing"],
  ["People and delivery", "Team coordination, planning, technical reports"],
];
const papers = [
  ["Contrasting temporal dynamics in global karst and non karst soil respiration", "Catena, first author", "10.1016/j.catena.2026.109978"],
  ["Future decline in the sensitivity of carbon use efficiency to soil formation rates in global karst ecosystems", "Catena, coauthor", "10.1016/j.catena.2026.110358"],
  ["Ecological restoration enhances potential soil formation in karst regions", "Catena, coauthor", "10.1016/j.catena.2026.110618"],
  ["How much biochar should be used in global ecological restoration?", "Biochar, coauthor", "10.1007/s42773-026-00603-1"],
];
const courses = [
  "Remote Sensing Image Processing", "Applications of Remote Sensing on Climate Change", "Thermal Infrared Remote Sensing",
  "Data Science", "Scientific Writing", "Environmental Chemistry", "Chemical Process Safety",
  "Materials Production and Environmental Science", "Global Environment Outlook", "Physical Geography",
  "Land Science and Severe Weather", "Characters and Chinese Stories", "China Panorama", "Elementary Chinese",
];
const cv = "https://docs.google.com/document/d/1i5AmbJS9mmEV50JU2gTRdhN72c3B3tEE_b3dbFtUDIE/edit?usp=sharing";

export default function HomePage() {
  return (
    <div className="home">
      <section className="top wrap">
        <div className="top-copy">
          <h1>I read coasts, seas and land.</h1>
          <p>Environmental scientist in Port Harcourt, working with satellites and models.</p>
          <div className="actions">
            <a className="btn" href="#work">See my work</a>
            <a className="btn ghost" href={cv} target="_blank" rel="noreferrer">Read my CV</a>
          </div>
        </div>
        <SeaWindow />
      </section>

      <section className="study wrap" id="work">
        <div>
          <h2>Can the rig move this month?</h2>
          <p>July closes most windows. I tested forecasts 72 hours ahead, and they beat the monthly average by only about 2%.</p>
          <Link href="/projects/offshore-metocean">Read the offshore study</Link>
        </div>
        <figure><img src="/figures/conformal_coverage_heatmap.png" alt="Heatmap of forecast coverage by month" loading="lazy" /></figure>
      </section>

      <section className="study flip wrap">
        <div>
          <h2>How uncertain is carbon storage?</h2>
          <p>A machine learning stand in for the reservoir simulator, tested on 30 unseen runs, with R² of 0.831. The chart says leakage, but it is the share reaching seal layers in a coarse benchmark model.</p>
          <Link href="/projects/spe11b-carbon">Read the storage study</Link>
        </div>
        <figure><img src="/figures/lgbm_pred_vs_sim.png" alt="Predicted against simulated values for 30 unseen runs" loading="lazy" /></figure>
      </section>

      <section className="study wrap">
        <div>
          <h2>How is the Ibeno shoreline changing?</h2>
          <p>262 transects from Landsat and Sentinel 2. I tested each trend method against years it had not seen.</p>
          <Link href="/projects/ibeno-shoreline">Read the shoreline study</Link>
        </div>
        <figure className="bars">
          <figcaption>Typical error on unseen years. Shorter is better.</figcaption>
          {rmse.map((r) => (
            <div key={r.name}>
              <span>{r.name}</span><b>{r.value} m</b>
              <i style={{ width: `${(r.value / 28.36) * 100}%` }} />
            </div>
          ))}
        </figure>
      </section>

      <section className="more wrap">
        <h2>More work</h2>
        <ul>
          {projects.slice(3).map((p) => (
            <li key={p.slug}><Link href={`/projects/${p.slug}`}><strong>{p.title}</strong><span>{p.status}</span></Link></li>
          ))}
        </ul>
      </section>

      <section className="tools">
        <div className="wrap">
          <h2>What I bring to a team</h2>
          <dl>{toolkit.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
          <p>I speak English fluently, conversational Mandarin and basic French.</p>
        </div>
      </section>

      <section className="papers wrap">
        <h2>Published research</h2>
        <ol>
          {papers.map(([title, where, doi]) => (
            <li key={doi}><a href={`https://doi.org/${doi}`} target="_blank" rel="noreferrer">{title}</a><span>{where}, 2026</span></li>
          ))}
        </ol>
      </section>

      <section className="school wrap">
        <div>
          <h2>Where I studied</h2>
          <p><strong>MScEng in Environmental Science</strong><br />University of the Chinese Academy of Sciences</p>
          <p><strong>Chemistry</strong><br />University of Calabar</p>
        </div>
        <details>
          <summary>Show my master&apos;s courses</summary>
          <ul>{courses.map((c) => <li key={c}>{c}</li>)}</ul>
        </details>
      </section>

      <section className="hello">
        <div className="wrap">
          <h2>Let’s discuss your next environmental project.</h2>
          <a className="btn sun" href="mailto:dollarskenita@gmail.com">Email me</a>
        </div>
      </section>
    </div>
  );
}
