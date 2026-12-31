import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { ArrowLeft, ArrowUpRight } from "lucide-react";
import { projects } from "@/data/projects";
import { WindowDial } from "@/components/window-dial";
import { EiaStory } from "@/components/eia-story";

const detail: Record<string, { context:string; approach:string[]; findings:string[]; limits:string; tools:string }> = {
  "ibeno-shoreline": {
    context:"How has the Ibeno shoreline changed over recent decades, and what can a transparent trend model tell us about possible future exposure? This study screens approximately 26 km of open sandy coast in Akwa Ibom, Nigeria.",
    approach:["Assembled multi-date Landsat and Sentinel-2 shoreline observations and quality-controlled the resulting intersections.","Constructed 262 shore-normal transects and compared linear, Theil–Sen and gradient-boosting approaches using a temporal hindcast.","Extended the selected trend approach to a 2050 screening projection, with uncertainty bands and supporting wave, transport and sea-level-rise context."],
    findings:["Theil–Sen hindcast median RMSE: 21.91 m, compared with 24.11 m for OLS.","A robust trend beat persistence (26.98 m) and gradient boosting (about 28 m).","The 2050 projection is exploratory because tidal correction is still pending."],
    limits:"This is a screening-level assessment, not a coastal engineering or design assessment. The current baseline is untided; the Sentinel-2 MNDWI comparison is not independent validation; uncertainty remains high at flagged transects. The projection should not be used for site design or setback decisions without further validation.",
    tools:"Python · GeoPandas · Rasterio · Google Earth Engine · Landsat · Sentinel-2 · Theil–Sen · GIS",
  },
  "offshore-metocean": {
    context:"Can short-duration metocean windows support useful operational screening, and how should uncertainty be communicated when environmental conditions are variable?",
    approach:["Prepared and merged metocean time series and derived climate and operational-window features.","Compared 72-hour storm-window forecasts with a monthly-climatology baseline.","Analysed extremes and conformal coverage, then developed simplified environmental loading proxies."],
    findings:["Forecasting 72 hours ahead, the model was only about 2% better than monthly climatology.","Overall forecast coverage was approximately 88%.","The simplified Wheeler–Morison proxy produced a peak base shear of 0.59 MN and a 14.11 MN·m moment across the investigated period range."],
    limits:"Screening only. The outputs are not certified structural calculations, a Marine Warranty Surveyor sign-off or a substitute for site-specific metocean validation, geotechnical investigation or full finite-element analysis.",
    tools:"Python · Pandas · Time-series analysis · Extreme-value statistics · Conformal prediction",
  },
  "spe11b-carbon": {
    context:"This benchmark study explores uncertainty in subsurface CO₂ storage using SPE11B Case B simulation workflows. It examines parameter sensitivity and whether a machine-learning surrogate can approximate selected simulation outputs.",
    approach:["Ran coarse, medium and fine grid studies using OPM Flow and pyopmspe11.","Generated a 100-run Latin hypercube ensemble for a 1,000-year benchmark scenario.","Trained and evaluated a LightGBM surrogate on 30 unseen runs grouped by simulation run; assessed permutation importance."],
    findings:["100 of 100 ensemble runs completed successfully.","The LightGBM surrogate achieved R² = 0.831 on 30 unseen runs.","Median reported CO₂ fraction in seal units was approximately 5.98%."],
    limits:"This is a benchmark study, not a real-site assessment or storage permit evaluation. The grid study is not converged; the ensemble uses a coarse grid, so absolute values are unreliable and should be treated as relative sensitivity signals. 'CO₂ fraction in seal units' is not evidence of leakage above the main seal.",
    tools:"OPM Flow · pyopmspe11 · Python · Latin hypercube sampling · LightGBM",
  },
  "practical-eia": {
    context:"A hypothetical gas-processing facility provides the setting for a practical Environmental Impact Assessment training exercise. The work explores how geospatial datasets can support baseline characterization and identify environmental receptors around a proposed footprint.",
    approach:["Prepared a project footprint and 5 km study area in QGIS and Google Earth Engine.","Built 2018 and 2025 land-cover and vegetation baselines using Sentinel-2 and a Random Forest classifier trained on ESA WorldCover labels.","Integrated terrain, hydrology, soil-carbon context, flood screening and receptor mapping; designed a 15-station sampling framework."],
    findings:["Produced comparative land-cover, NDVI, terrain, hydrology, receptor and flood-screening maps.","Random Forest agreed with held out WorldCover labels about 74.5% of the time. This is not field accuracy.","Identified mapped receptors and nearest-river context to inform baseline sampling and impact pathways."],
    limits:"This is a hypothetical training scenario, not an actual facility proposal, regulatory EIA or field-verified baseline. Classification accuracy, raster resolution, seasonal effects and proxy flood indicators should be considered when interpreting outputs.",
    tools:"QGIS · Google Earth Engine · Sentinel-2 · Sentinel-1 · Random Forest · Python",
  },
  "soil-respiration": {
    context:"Soil respiration is a major pathway through which carbon moves from terrestrial ecosystems to the atmosphere. My master's research investigates whether global patterns and model relationships differ between karst and non-karst environments.",
    approach:["Compare global soil respiration patterns across karst and non-karst settings.","Examine how environmental predictors and system heterogeneity relate to model performance.","Evaluate uncertainty and the consequences of broad environmental classifications for global-scale inference."],
    findings:["The work highlights the importance of distinguishing environmental systems when interpreting global soil-carbon processes.","Model evaluation considers both explanatory performance and predictive robustness."],
    limits:"This page is a research overview, not a substitute for the thesis or its full methods and results. Quantitative findings and publication links will be added alongside the final verified research record.",
    tools:"Environmental data analysis · Statistical modelling · Machine learning · Global synthesis",
  },
  "forest-ml": {
    context:"This computational workflow investigates forest-type observations and gridded climate information, with an emphasis on reliable processing of large spatial datasets.",
    approach:["Prepare and quality-check forest-type observations, retaining the defined forest classes.","Process large raster datasets in blocks to avoid unnecessary memory pressure.","Connect historical and future climate scenario data to forest-type analysis."],
    findings:["The workflow is structured around reproducible data preparation and spatially explicit analysis.","Large raster processing is designed to be memory-aware rather than loading full scenes into memory."],
    limits:"This is a developing research workflow. It should not be interpreted as a validated climate-impact forecast until model design, evaluation and uncertainty analysis are documented.",
    tools:"Python · Rasterio · NumPy · Machine learning · CMIP6",
  },
};

export function generateStaticParams() { return projects.map((p) => ({ slug: p.slug })); }
export async function generateMetadata({ params }: { params: Promise<{slug:string}> }): Promise<Metadata> {
  const {slug}=await params; const project=projects.find(p=>p.slug===slug);
  return { title: project?.title ?? "Project" };
}
export default async function ProjectDetailPage({ params }: { params: Promise<{slug:string}> }) {
  const {slug}=await params; const project=projects.find(p=>p.slug===slug); const content=detail[slug];
  if(!project || !content) notFound();
  return <><section className="detail-hero"><div className="detail-cover"><img src={project.image} alt={project.imageAlt}/></div><div className="container detail-hero-copy"><Link className="back-link" href="/projects"><ArrowLeft size={15}/> All projects</Link><span className="eyebrow">{project.category} / {project.number}</span><h1>{project.title}</h1><p>{project.summary}</p><div className="tag-row">{project.tags.map(t=><span className="tag tag-light" key={t}>{t}</span>)}</div></div></section>
  <section className="section-pad"><div className="container detail-grid"><aside className="detail-aside"><span className="eyebrow">PROJECT SNAPSHOT</span><div><small>STATUS</small><strong>{project.status}</strong></div><div><small>METHODS & TOOLS</small><p>{content.tools}</p></div><div><small>REPOSITORY</small><a href="https://github.com/Meiguode/Portfolio" target="_blank" rel="noreferrer">View source files <ArrowUpRight size={14}/></a></div></aside><div className="detail-body">{slug==="offshore-metocean" && <WindowDial />}{slug==="practical-eia" ? <EiaStory /> : <><article><span className="eyebrow">01 / CONTEXT</span><h2>The question<br /><em>behind the work.</em></h2><p>{content.context}</p></article><article><span className="eyebrow">02 / APPROACH</span><h2>Turning questions<br />into <em>method.</em></h2><ol className="method-list">{content.approach.map((x,i)=><li key={x}><span>0{i+1}</span><p>{x}</p></li>)}</ol></article><article><span className="eyebrow">03 / SELECTED OUTPUTS</span><h2>What the analysis <em>shows.</em></h2><ul className="finding-list">{content.findings.map(x=><li key={x}>{x}</li>)}</ul></article><article className="limits-box"><span className="eyebrow">04 / INTERPRETATION & LIMITS</span><h3>Evidence needs context.</h3><p>{content.limits}</p></article></>}</div></div></section><section className="next-project"><div className="container"><span className="eyebrow light">KEEP EXPLORING</span><h2>More questions.<br /><em>More ways in.</em></h2><Link className="button button-light" href="/projects">Back to all projects <ArrowUpRight size={16}/></Link></div></section></>;
}