import Link from "next/link";
import { ArrowLeft } from "lucide-react";
export default function NotFound(){return <section className="not-found"><span className="eyebrow">404 / NOT FOUND</span><h1>This path<br/><em>ends here.</em></h1><p>The page you're looking for may have moved.</p><Link className="button button-dark" href="/"><ArrowLeft size={16}/> Back home</Link></section>}