import Link from "next/link";
import { ArrowDown, ArrowUpRight, MoveUpRight, ScanLine, Layers3, FlaskConical } from "lucide-react";
import { ProjectCard } from "@/components/project-card";
import { projects } from "@/data/projects";

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="hero-image" />
        <div className="hero-orb orb-a" /><div className="hero-orb orb-b" />
        <div className="hero-wave" /><div className="hero-wave wave-back" />
        <div className="container hero-content">
          <div className="hero-kicker"><span className="status-dot" /> DOLLARS KENTHOUKY · ENVIRONMENTAL SCIENCE & RESEARCH</div>
          <h1>Making sense of<br />complex <em>environments.</em></h1>
          <div className="hero-bottom">
            <p className="hero-intro">I work across environmental science, geospatial intelligence and computational methods — turning complex data into clearer ways of understanding the world.</p>
            <div className="hero-actions"><Link className="button button-light" href="/projects">Explore my work <MoveUpRight size={16} /></Link><Link className="text-link light-link" href="/about">A little about me <ArrowUpRight size={15} /></Link></div>
          </div>
          <div className="hero-scroll"><span>SCROLL TO EXPLORE</span><ArrowDown size={15} /></div>
        </div>
        
      </section>

      <section className="intro-section section-pad">
        <div className="container intro-grid">
          <div><span className="eyebrow">A CONNECTED WAY OF THINKING</span><h2>Different disciplines.<br /><em>One curious mind.</em></h2></div>
          <div className="intro-copy"><p className="lead">Environmental questions rarely fit neatly inside one discipline. My work brings together scientific inquiry, spatial thinking and computational tools to investigate how natural and human systems behave.</p><p>From tracing a changing coastline to modelling carbon processes or building a geospatial assessment, I enjoy moving between the question, the data and the method — and making the results understandable.</p><Link className="text-link" href="/about">Discover my approach <ArrowUpRight size={16} /></Link></div>
        </div>
      </section>

      <section className="discipline-band">
        <div className="container discipline-grid">
          <div className="discipline-item"><ScanLine /><span>01</span><h3>Environmental<br />systems</h3><p>Land, water, climate and ecosystem processes.</p></div>
          <div className="discipline-item"><Layers3 /><span>02</span><h3>Spatial &<br />remote sensing</h3><p>Seeing patterns and change across landscapes.</p></div>
          <div className="discipline-item"><FlaskConical /><span>03</span><h3>Research &<br />modelling</h3><p>Asking rigorous questions and testing ideas.</p></div>
          <div className="discipline-item"><MoveUpRight /><span>04</span><h3>Data &<br />computation</h3><p>Building reproducible analytical workflows.</p></div>
        </div>
      </section>

      <section className="section-pad projects-section">
        <div className="container">
          <div className="section-heading"><div><span className="eyebrow">SELECTED WORK / 2024—2026</span><h2>Research in <em>practice.</em></h2></div><Link className="text-link" href="/projects">View all projects <ArrowUpRight size={16} /></Link></div>
          <div className="project-grid">{projects.slice(0, 3).map((project) => <ProjectCard key={project.slug} project={project} />)}</div>
        </div>
      </section>

      <section className="statement-section">
        <div className="statement-image" />
        <div className="container statement-content"><span className="eyebrow light">THE THREAD THROUGH THE WORK</span><p>Good analysis is not just about having more data. It is about asking <em>better questions</em>, choosing methods carefully and being honest about what the evidence can — and cannot — tell us.</p><Link className="button button-outline-light" href="/research">Explore my research <ArrowUpRight size={16} /></Link></div>
      </section>

      <section className="section-pad capability-preview">
        <div className="container capability-grid">
          <div><span className="eyebrow">TOOLS ARE A MEANS, NOT THE POINT</span><h2>From field-scale questions<br />to <em>computational workflows.</em></h2><p className="body-large">I combine domain knowledge with practical technical skills to move from raw observations to defensible insights.</p><Link className="text-link" href="/capabilities">Explore capabilities <ArrowUpRight size={16} /></Link></div>
          <div className="capability-list"><div><span>01</span><strong>Geospatial analysis & GIS</strong><small>QGIS · Google Earth Engine · Raster & vector workflows</small></div><div><span>02</span><strong>Scientific programming</strong><small>Python · R · Data pipelines · Reproducible analysis</small></div><div><span>03</span><strong>Statistical & machine learning</strong><small>Regression · Random forests · Surrogate modelling</small></div><div><span>04</span><strong>Research communication</strong><small>Scientific writing · Visualisation · Technical reporting</small></div></div>
        </div>
      </section>

      <section className="contact-strip"><div className="container contact-strip-inner"><div><span className="eyebrow light">HAVE A QUESTION OR AN IDEA?</span><h2>Let's make something<br /><em>meaningful.</em></h2></div><Link className="round-link large" href="/contact" aria-label="Contact Dollars Kenthouky"><ArrowUpRight /></Link></div></section>
    </>
  );
}