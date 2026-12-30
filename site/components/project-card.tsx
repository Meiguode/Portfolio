import Link from "next/link";
import { ArrowUpRight } from "lucide-react";

export type Project = {
  slug: string;
  number: string;
  category: string;
  title: string;
  summary: string;
  tags: string[];
  image: string;
  imageAlt: string;
  status: string;
};

export function ProjectCard({ project }: { project: Project }) {
  return (
    <Link href={`/projects/${project.slug}`} className="project-card">
      <div className="project-image">
        <img src={project.image} alt={project.imageAlt} loading="lazy" />
        <span className="project-number">{project.number}</span>
        <span className="project-arrow"><ArrowUpRight size={20} /></span>
      </div>
      <div className="project-meta"><span>{project.category}</span><span>{project.status}</span></div>
      <h3>{project.title}</h3>
      <p>{project.summary}</p>
      <div className="tag-row">{project.tags.map((tag) => <span className="tag" key={tag}>{tag}</span>)}</div>
    </Link>
  );
}