# Dollars Kenthouky — Environmental Research Portfolio

A responsive, multi-page portfolio built with Next.js, TypeScript and plain CSS. The site is intentionally static-first: no database, authentication or server-side content service is required.

## Run locally

From this directory:

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Validate and build

```bash
npm run typecheck
npm run build
```

## Deploy to Vercel

1. Import the `Meiguode/Portfolio` GitHub repository into Vercel.
2. Set **Root Directory** to `site`.
3. Keep the framework preset as **Next.js**.
4. Use `npm run build` as the build command and leave the output directory at its default.
5. Deploy a preview first, review it on desktop and mobile, then promote it to production.

The project uses static generation for project detail routes. Existing research scripts, data and analysis folders at the repository root are left intact.

## Content maintenance

- Project cards and summaries: `data/projects.ts`
- Case-study narratives and limitations: `app/projects/[slug]/page.tsx`
- Page content: `app/`
- Design tokens and responsive styles: `app/globals.css`
- Reusable navigation and footer: `components/site-shell.tsx`

Before publishing, add verified contact details, professional profile URLs, exact academic dates and any publication records. Avoid adding confidential datasets or credentials to the public repository.
