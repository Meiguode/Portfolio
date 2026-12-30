import type { Metadata } from "next";
import { ProjectCard } from "@/components/project-card";
import { projects } from "@/data/projects";
export const metadata: Metadata = { title: "Projects" };
export default function ProjectsPage() {
  return <><section className="page-hero page-hero-cream compact-hero"><div className="container"><span className="eyebrow">PROJECT ARCHIVE / SELECTED WORK</span><h1>Questions, methods<br />& <em>evidence.</em></h1><p className="page-lede">A collection of research and technical workflows across environmental systems, geospatial analysis, modelling and data science.</p></div></section>
  <section className="section-pad projects-archive"><div className="container"><div className="archive-top"><span>{String(projects.length).padStart(2,"0")} PROJECTS / MULTIPLE DISCIPLINES</span><span>SELECT A STUDY TO EXPLORE ↘</span></div><div className="project-grid">{projects.map(project=><ProjectCard key={project.slug} project={project}/>)}</div><p className="archive-note">Project status and scope are identified on each case study. Some entries are training or benchmark studies; screening outputs are not presented as engineering design or regulatory approval.</p></div></section></>;
}