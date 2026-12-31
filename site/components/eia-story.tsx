type Figure = { src: string; alt: string; caption: string; width: number; height: number };
type Step = { title: string; text: string[]; figures: Figure[]; pair?: boolean };

const steps: Step[] = [
  {
    title: "Where would it go?",
    text: [
      "The scenario puts a gas processing facility in Obio-Akpor, just north of Port Harcourt. The footprint is a square of 1 km by 1 km, or 100 hectares. I drew a study area reaching 5 km around it, because dust, noise and runoff do not stop at a fence.",
      "The map already says something important: this is a busy place, with towns, main roads and streams on every side.",
    ],
    figures: [{ src: "location", width: 1800, height: 1222, alt: "Three maps locating the study area in Nigeria, Rivers State and Obio-Akpor, with the footprint in red and the 5 km study area dashed", caption: "The footprint (red) and the 5 km study area (dashed) in Obio-Akpor, Rivers State." }],
  },
  {
    title: "Which way does the land fall?",
    text: [
      "Elevation in the study area runs from about 1 m below sea level to 34 m above it, and no slope is steeper than about 6 degrees. The footprint sits on higher ground between two valleys that drop towards the south.",
      "That makes the valleys the natural path for runoff, so they are the first places I would worry about.",
    ],
    pair: true,
    figures: [
      { src: "elevation", width: 1800, height: 1037, alt: "Elevation map showing the footprint on higher ground between two low valleys that meet in the south", caption: "Elevation. Blue is low ground, orange is high ground." },
      { src: "slope", width: 1800, height: 1588, alt: "Slope map showing mostly flat land with steeper edges along the two valleys", caption: "Slope. The steeper edges trace the two valleys." },
    ],
  },
  {
    title: "How close is the water?",
    text: [
      "Next I drew bands of 100 m, 500 m and 1 km around every mapped river. The footprint stays outside the 500 m band, but parts of it fall within 1 km of a river.",
      "These bands are screening distances, not legal setbacks. They tell a field team which streams to sample first.",
    ],
    figures: [{ src: "water", width: 1800, height: 1212, alt: "Map of rivers in the study area with 100 m, 500 m and 1 km bands around them and the footprint between two rivers", caption: "Mapped rivers with 100 m, 500 m and 1 km bands." }],
  },
  {
    title: "What has already changed?",
    text: [
      "A baseline is not only what is there today. I trained a Random Forest classifier in Google Earth Engine on Sentinel-2 images to compare 2018 with 2025.",
      "In 2018 the north of the study area is mapped mostly as forest and dense vegetation. By 2025 much of it is mapped as grassland and shrub. That points to change before any facility exists, which matters when deciding what a new project is responsible for.",
      "I read it with care. The classifier agreed with held out WorldCover labels about 74.5% of the time, and the season of each image can shift the result. Fieldwork would have to confirm it.",
    ],
    pair: true,
    figures: [
      { src: "landcover-2018", width: 1800, height: 1303, alt: "2018 land cover map with dense vegetation in the north and built-up land in the centre and south", caption: "Land cover in 2018. Dark green is forest and dense vegetation." },
      { src: "landcover-2025", width: 1800, height: 1303, alt: "2025 land cover map with grassland and shrub in the north and built-up land in the centre and south", caption: "Land cover in 2025. Light green is grassland and shrub." },
    ],
  },
  {
    title: "Does it flood?",
    text: [
      "I used Sentinel-1 radar, which sees through cloud, to look for flooding in 2022. The first pass flagged about 1.16 hectares. Once I removed permanent water, nothing was left.",
      "It would be easy to write that the site does not flood. The honest answer is that this method did not find flooding. Dense vegetation, missing images and the thresholds I chose could all hide it.",
    ],
    figures: [{ src: "flood", width: 1800, height: 1275, alt: "Flood screening map for 2022 over built-up land, forest and open water, with a note that no flood candidates remained after permanent water was removed", caption: "Flood screening for 2022, over the land cover that could be exposed." }],
  },
  {
    title: "So where do we sample?",
    text: [
      "This is where the maps become a plan. I placed 15 stations: 4 for soil, 3 for groundwater, 3 for surface water, 3 for vegetation and 2 reference points at the edge of the study area for comparison.",
      "Together they follow up what the maps suggested. From here the work moves to the field and the laboratory, where water and soil samples can say what a satellite cannot.",
    ],
    figures: [{ src: "sampling", width: 1800, height: 1265, alt: "Map of 15 proposed sampling stations for soil, groundwater, surface water, vegetation and reference points", caption: "The 15 proposed sampling stations." }],
  },
];

export function EiaStory() {
  return <div className="eia-story">
    <article><h2>What can we learn <em>before anyone visits the site?</em></h2>
      <p>Imagine a company wants to build a gas processing plant near Port Harcourt. Before the first field trip, somebody has to work out what is there, what could be harmed and where to look first.</p>
      <p>I built this case to show how far free satellite data, Google Earth Engine and QGIS can take that first step. I presented it to colleagues at Technology Partners International in December 2026. The facility is hypothetical. The place and the data are real.</p>
    </article>
    {steps.map((s, i) => <article key={s.title}>
      <h2><span className="eia-step">{i + 1}</span>{s.title}</h2>
      {s.text.map((t) => <p key={t}>{t}</p>)}
      <div className={s.pair ? "eia-figures eia-pair" : "eia-figures"}>
        {s.figures.map((f) => <figure key={f.src}>
          <a href={`/figures/eia/${f.src}.webp`} target="_blank" rel="noreferrer" aria-label={`Open full size: ${f.caption}`}><img src={`/figures/eia/${f.src}.webp`} alt={f.alt} width={f.width} height={f.height} loading="lazy" /></a>
          <figcaption>{f.caption}</figcaption>
        </figure>)}
      </div>
    </article>)}
    <article className="limits-box"><h3>What this can and cannot tell you</h3>
      <p>This is a training case, not a real proposal, a regulatory EIA or a baseline checked in the field. Satellite maps guide the questions. Fieldwork and laboratory results answer them.</p>
      <p>I developed it while studying Kate Alison&rsquo;s course, Environmental Analysis with QGIS &amp; Google Earth Engine. Data: Sentinel-1, Sentinel-2, Copernicus DEM GLO-90, ESA WorldCover, JRC Global Surface Water, HydroRIVERS and OpenStreetMap contributors.</p>
    </article>
  </div>;
}
