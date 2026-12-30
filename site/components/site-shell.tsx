"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { Menu, X } from "lucide-react";
import { Reveal } from "@/components/reveal";

const links = [
  { href: "/", label: "Home" },
  { href: "/about", label: "About" },
  { href: "/research", label: "Research" },
  { href: "/projects", label: "Projects" },
  { href: "/capabilities", label: "Skills" },
  { href: "/contact", label: "Contact" },
];

export function SiteShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <>
      <a className="skip-link" href="#main">Skip to content</a>
      <header className="site-header">
        <div className="nav-wrap">
          <Link className="wordmark" href="/" onClick={() => setOpen(false)} aria-label="Dollars Kenthouky home">
            Dollars Kenthouky
          </Link>
          <button className="mobile-toggle" aria-label={open ? "Close navigation" : "Open navigation"} aria-expanded={open} onClick={() => setOpen(!open)}>
            {open ? <X size={21} /> : <Menu size={21} />}
          </button>
          <nav className={open ? "main-nav is-open" : "main-nav"} aria-label="Main navigation">
            {links.map((link) => (
              <Link key={link.href} href={link.href} onClick={() => setOpen(false)} className={pathname === link.href || (link.href !== "/" && pathname.startsWith(link.href)) ? "nav-link active" : "nav-link"}>
                {link.label}
              </Link>
            ))}
            <a className="nav-cta" href="mailto:dollarskenita@gmail.com">Email me</a>
          </nav>
        </div>
      </header>
      <main id="main">{children}</main>
      <Reveal />
      <footer className="site-footer">
        <div className="footer-bottom">
          <span>© {new Date().getFullYear()} Dollars Kenthouky</span>
          <div><a href="mailto:dollarskenita@gmail.com">Email</a><a href="https://www.linkedin.com/in/dollars-ita/" target="_blank" rel="noreferrer">LinkedIn</a><a href="https://github.com/Meiguode" target="_blank" rel="noreferrer">GitHub</a></div>
        </div>
      </footer>
    </>
  );
}