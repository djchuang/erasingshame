# Erasing Shame — erasingshame.com

Static site for the *Erasing Shame* podcast, built with [Astro](https://astro.build) and hosted on GitHub Pages.
Content was migrated from the WordPress site, and every old URL (posts, pages, `/category/...`, `/tag/...`) still resolves.

## Editing in the browser

Go to [erasingshame.com/admin/](https://erasingshame.com/admin/) to add or edit posts and pages, and manage categories and tags. The editor is [Sveltia CMS](https://sveltiacms.app/en/docs).

1. Choose **Sign In Using Access Token** and follow the link to create a GitHub token. Limit it to this repository, with **Contents: Read and write**. The token is kept in your browser, so don't sign in on a shared computer.
2. Choose **New**, fill in the form, and use **Insert** in the body to add a Spotify or YouTube player.
3. **Save** commits to `main`, which publishes the site. Turn on **Draft** to save without publishing. This repository is public, so drafts can be read on GitHub.

New pages aren't added to the site menu. To link one there, edit `NAV` in `src/lib/site.ts`. To put a page under another address, such as `/about/team/`, set its **Parent Folder**.

The editor's settings are in `public/admin/config.yml`. New uploads go to `public/images/uploads/`.

## Adding a new episode by hand

Create `src/content/posts/<url-slug>.md`. The file name becomes the URL (`erasingshame.com/<url-slug>/`).

```markdown
---
title: "Episode title"
date: "2026-12-10T10:00:00"
slug: "url-slug"
description: "One or two sentences for search engines and social cards."
youtube: "VIDEO_ID"          # used for the card thumbnail
categories: ["episodes"]
tags: ["book"]
---

Episode intro text in Markdown…

<figure class="embed embed-audio"><iframe src="https://open.spotify.com/embed/episode/EPISODE_ID" height="152" loading="lazy"></iframe></figure>

<figure class="embed embed-video"><iframe src="https://www.youtube-nocookie.com/embed/VIDEO_ID" allowfullscreen loading="lazy"></iframe></figure>
```

Posts whose categories include `episodes` (or a season under it) are treated as episodes; anything else (e.g. `articles`, `stories`) is shown as an article.
Commit to `main` and the site rebuilds and deploys automatically.

## Where things live

| What | Where |
| --- | --- |
| Posts / episodes | `src/content/posts/*.md` |
| Pages (nested paths kept, e.g. `about/faqs.md`) | `src/content/pages/` |
| Home page text | `src/content/pages/home.md` |
| Menu, subscribe links, social links | `src/lib/site.ts` |
| Colors and layout | `src/styles/global.css` |
| Category names, tag names | `src/data/taxonomy.json` |
| Short links and old-URL redirects | `src/data/redirects.json` |
| Images from WordPress | `public/wp-content/uploads/` (same paths as before) |

`<p>%%EPISODE_LIST:6:grid%%</p>` inside a page inserts the latest N episodes (`grid` or `list`). Use `all` in place of the number to list every episode.

`<p>%%CONTACT_FORM%%</p>` inserts the contact form. [Web3Forms](https://web3forms.com) emails each message to the address its access key was created for (`CONTACT_FORM` in `src/lib/site.ts`). In the Web3Forms dashboard, hCaptcha must be turned on for the form, or spam can skip the captcha.

## Local development

```sh
npm install
npm run dev       # http://localhost:4321
npm run build     # builds to dist/ and generates the search index
```

## Deployment

`.github/workflows/deploy.yml` builds and deploys on every push to `main`.

- Without a custom domain it publishes to `https://djchuang.github.io/erasingshame/`.
- Set the repository variable **`CUSTOM_DOMAIN`** to `erasingshame.com` (Settings → Secrets and variables → Actions → Variables) and the build writes a `CNAME` file and serves from the domain root, so all WordPress URLs match.

On each run the workflow also downloads any image listed in `scripts/media-manifest.txt` that is not yet in `public/` from the old WordPress site and commits it, so uploads stay in the repo after WordPress is shut down.

## Re-importing from WordPress

```sh
pip install markdownify
python3 scripts/wp_to_astro.py path/to/export.xml
```

This regenerates `src/content`, `src/data`, and the media manifest (it overwrites hand edits to those files).
Don't commit the WordPress XML export: it contains account emails and commenter details.
