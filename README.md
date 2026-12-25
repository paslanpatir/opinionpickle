# Opinion Pickle: publishing guide

This guide covers writing posts, adding media, publishing changes, and connecting
the site to a domain. Commands are for **PowerShell on Windows**. Run them from
the repository root:

```powershell
cd C:\Users\Pelin\Documents\Projects\opinionpickle
```

## How the site works

- The source and posts live in the public [GitHub repository](https://github.com/paslanpatir/opinionpickle).
- [Hugo](https://gohugo.io/) builds the site using the PaperMod theme.
- [GitHub Actions](https://github.com/paslanpatir/opinionpickle/actions) builds and deploys changes pushed to `main`.
- GitHub Pages serves the result at `https://opinionpickle.com/`. The `www` address is configured to redirect to the root domain.
- The domain remains registered and renewed with GoDaddy; changing website hosting does not transfer it.

Important locations:

| Location | Purpose |
| --- | --- |
| [`content/`](content/) | Posts and their images |
| [`hugo.toml`](hugo.toml) | Site settings, menus, time zone, and Analytics ID |
| [`layouts/index.html`](layouts/index.html) | Custom homepage layout |
| [`assets/css/extended/custom.css`](assets/css/extended/custom.css) | Custom styling |
| [`static/`](static/) | Files available at the site root, such as the logo |
| [`.github/workflows/hugo.yaml`](.github/workflows/hugo.yaml) | Build and deployment workflow |
| `themes/PaperMod/` | Theme, stored as a Git submodule |
| `public/` | Generated site, not the source of posts |

**Privacy:** This is a public repository. Anything committed and pushed,
including drafts and Git history, can be read by others. Do not commit
credentials, private notes, unpublished writing you need to keep private, or
the WordPress XML export.

**Generated files:** The repository currently tracks files under `public/`.
Hugo recommends not committing generated output. Until that is addressed
separately, use the memory-only preview below, stage only the intended source
files, and review the staged changes before committing. A GitHub Actions build
starts with the tracked `public/` files, so obsolete generated files can also
remain in a deployment; do not assume deleting source content alone removes
every old generated page. Do not edit `public/` to change the site.

## Before you begin

Install Git and Hugo, and confirm they work:

```powershell
git --version
hugo version
```

The workflow specifies its Hugo version in
[`.github/workflows/hugo.yaml`](.github/workflows/hugo.yaml); using the same
version locally makes previews more consistent. To set up the project on a new
computer, clone it with the theme:

```powershell
git clone --recurse-submodules https://github.com/paslanpatir/opinionpickle.git
cd opinionpickle
```

If you already cloned without the theme, run this from the repository root:

```powershell
git submodule update --init --recursive
```

Before starting work, inspect your branch and changes:

```powershell
git status
```

If the working tree is clean, update it with `git pull --ff-only`. If you
already have changes, review and preserve them before pulling; do not discard
them just to make the command work.

## Add a new post

### Optional: prepare a draft in Draft Opinion

You can use [Draft Opinion](https://draftopinion.lovable.app/), the author's
Lovable app, to prepare a post before publishing. Sign in, prepare your draft,
and then use its content to create the post in this repository as described
below. Review the text, front matter, and image references before previewing
and publishing. Follow the GitHub publishing steps below to deploy from this
repository.

### 1. Choose a section and a URL

The current homepage uses these sections:

| Section | Post folder |
| --- | --- |
| Aşklar ve Dertler | `content\asklar-ve-dertler\` |
| Ayrılıklı Günler | `content\ayrilikli-gunler\` |
| Betimlemeler | `content\betimlemeler\` |
| Sanrılar | `content\sanrilar\` |
| Dostlarla Beş Çayı | `content\dostlarla-bes-cayi\` |

Choose a short, unique lowercase slug using letters, numbers, and hyphens, for
example `yeni-bir-hikaye`. Avoid changing a published post's URL without
planning redirects: existing search results and links may otherwise break.

### 2. Create the post folder and file

In VS Code, create a folder and an `index.md` file inside it. For example:

```text
content/
  asklar-ve-dertler/
    yeni-bir-hikaye/
      index.md
      cover.jpg
      sahil.jpg
```

The image files are optional; add them as described below. Put this example in
`index.md`, then replace the text, date, and image information:

```markdown
---
title: "Yeni bir hikâye"
date: "2026-12-25T10:00:00+03:00"
draft: true
categories: ["asklar-ve-dertler"]
tags: ["Hikâye", "İstanbul"]
summary: "Yazının kısa bir tanıtımı."
cover:
  image: "cover.jpg"
  alt: "Gün batımında deniz kıyısı"
  relative: true
---

Yazınızın ilk paragrafı buraya gelir.

## Bir ara başlık

Yazının devamı.
```

The front matter is the block between the two `---` lines. Keep `cover` only
if the named image exists in this post's folder. The `summary` appears on the
homepage card; it is optional. Choose the category corresponding to the
section and edit the tags as needed. Set the date to the intended publication
date and time; `+03:00` is an explicit Istanbul offset. Hugo's configured
`timeZone` is `Europe/Istanbul` for dates without an offset.

This example uses YAML front matter. The default archetype uses TOML; both work,
but do not mix the two formats inside one front matter block. The post URL is
normally based on its section and folder, for example
`/asklar-ve-dertler/yeni-bir-hikaye/`. Some imported posts have an explicit
`url` and `canonicalURL` to preserve their old addresses. Do not copy those
values from another post.

`draft: true` prevents Hugo's normal production build from publishing the
page, but **does not make the source private on GitHub**. A future-dated post
is also normally omitted until its date. A new build must run after that date
for it to appear; the current workflow has no scheduled rebuild.

### 3. Preview locally

From the repository root:

```powershell
hugo server --renderToMemory --buildDrafts --buildFuture
```

Open the **Web Server is available at** address printed in the terminal,
usually `http://localhost:1313/`. Hugo watches for changes while it runs.
Stop it with `Ctrl+C`.

The custom homepage excludes drafts even in a draft preview. Open the post's
direct local URL to check a draft. `--buildFuture` lets you preview future
posts; neither preview flag changes what the deployment publishes.

Check the title, spelling, images, links, and appearance on a narrow screen.
When ready, change `draft: true` to `draft: false` and save.

### 4. Publish

Follow [Publish changes](#publish-changes) below. Add the post's entire folder
so its Markdown and images are included, and check the live post after the
workflow completes.

## Add images and other media

### A cover image

1. Copy your image into the post's folder, next to `index.md`. For example:

   ```powershell
   Copy-Item "C:\Users\Pelin\Pictures\my-photo.jpg" "content\asklar-ve-dertler\yeni-bir-hikaye\cover.jpg"
   ```

   Replace the source and destination with your actual paths. Creating the
   folder first is required. The file extension and the name in front matter
   must match.
2. Add the `cover` block shown in the post example. Describe the image in
   `alt` text.
3. Preview the homepage and the article. The homepage layout looks for the
   cover as a file in the post bundle; a cover stored elsewhere may not show
   there.

### An image inside the article

Copy the file into the same post folder and add Markdown below the front matter:

```markdown
![Gün batımında sahil](sahil.jpg)
```

Use the real filename and meaningful alternative text. Prefer modestly sized
images; a large original can slow down the page and make the Git repository
large. Keep your own backups and use media you have permission to publish.

### Other files

Post-specific PDFs, audio, or video can also be placed in the post folder and
linked by filename, for example `[Download the PDF](dosya.pdf)`. Use suitable
formats and test them in a browser. Large video files are usually better hosted
elsewhere and linked or embedded; GitHub blocks regular Git files over 100 MiB.
Check privacy and copyright before uploading or embedding media.

### Optional: image optimization script

You do **not** have to run a script to add an image. If you choose to use
[`scripts/optimize_images.py`](scripts/optimize_images.py), it needs Python and
Pillow. If Pillow is missing, install it with `python -m pip install Pillow`.
From the repository root, the command is:

```powershell
python scripts\optimize_images.py
```

**Read this before running it:**

- It scans image files throughout `content/`, not just the new post, and can
  overwrite them. It handles JPEG, PNG, and WebP files; covers are limited to
  800 pixels wide and other images to 600 pixels wide.
- It stores originals under `.original_images/`, which Git ignores, and writes
  `.optimized.json` state files in processed folders. Keep a separate backup:
  ignored files are not included in Git pushes or new clones.
- If an original backup already exists at the same path, the script can reuse
  that older backup instead of a newly replaced image. Do not run it on a
  replacement with the same filename without first checking your backups.
- Review `git status` and the resulting files before staging anything. The
  separate `add_cover_to_index.py` script also changes posts throughout
  `content/`; it is not required for the manual workflow above.

## Publish changes

1. Preview and save your changes. Confirm the post is no longer a draft and its
   date is not in the future.
2. Review the working tree:

   ```powershell
   git status
   ```

3. Stage only the intended files. For the example post:

   ```powershell
   git add -- content\asklar-ve-dertler\yeni-bir-hikaye
   git diff --cached --stat
   git diff --cached
   ```

   Check for unintended files, private information, and generated `public/`
   changes. If you changed other source files intentionally, stage those by
   their specific paths too. Avoid `git add .` when there are unrelated
   changes. Do not commit the ignored WordPress export or original backups.
4. Commit and push:

   ```powershell
   git commit -m "Add new blog post"
   git push origin main
   ```

5. Open [GitHub Actions](https://github.com/paslanpatir/opinionpickle/actions),
   select the latest **Build and deploy** run, and wait for both build and
   deploy to succeed. A successful push alone does not mean the site deployed.
6. Open the live site and the post's direct URL. If the run failed, open the
   failing step's log, fix the source, commit, and push again.

To redeploy the current `main` without a new commit, open **Actions → Build
and deploy → Run workflow**, select `main`, and run it. This rebuilds what is
already on GitHub, not uncommitted local changes.

## Recreate GitHub Pages deployment

This is the setup order for the existing project. It is already configured;
you do not need to repeat it for every post.

1. Make sure the repository and `main` branch exist on GitHub, the theme
   submodule is committed, and the source can build locally. For a new clone,
   initialize the theme as shown above.
2. In the repository, open **Settings → Pages** and set **Build and deployment
   → Source** to **GitHub Actions**.
3. Keep the existing
   [workflow](.github/workflows/hugo.yaml) at `.github\workflows\hugo.yaml`.
   It checks out submodules, builds Hugo, and deploys on pushes to `main` or a
   manual run. Its time zone is `Europe/Istanbul`; the Hugo version is pinned
   there. Change versions deliberately and verify the Actions run afterward.
4. Push your source and workflow to `main`. Check **Actions** for successful
   build and deploy jobs. Before a custom domain is connected, a project site
   normally uses `https://paslanpatir.github.io/opinionpickle/`.
5. Connect the custom domain using the next section, then run the workflow
   again so the build uses the configured Pages base URL.

The workflow passes the Pages base URL to Hugo. The site's
[`hugo.toml`](hugo.toml) also contains the intended production `baseURL`.
If moving to a different primary domain, update it and review any explicit
`canonicalURL` values in posts.

## Connect or reconnect the GoDaddy domain

The following uses `opinionpickle.com` as the primary address and redirects
`www.opinionpickle.com` to it. Do not repeat these DNS changes if they are
already correct. Save a copy or screenshot of existing DNS records first, and
keep the old WordPress site and backups until the new site has been tested.
DNS changes can temporarily send different visitors to different servers.

1. **Verify ownership first.** On GitHub, open your profile **Settings →
   Pages → Add a domain**, enter `opinionpickle.com`, and follow the displayed
   instructions to add the unique TXT verification record in your DNS
   provider. Return to GitHub and complete verification. Keep that TXT record;
   its value is supplied by GitHub, not this guide.
2. **Configure GitHub Pages before changing website DNS.** In the repository's
   **Settings → Pages → Custom domain**, save `opinionpickle.com`. Account
   verification and repository custom-domain configuration are separate steps.
   With this GitHub Actions workflow, a `CNAME` file is not required.
3. **Configure DNS.** In GoDaddy's domain dashboard, open **DNS**. If the domain
   uses another provider's nameservers, make the changes at that provider
   instead. Add these records, using the default TTL:

   | Type | Name | Value |
   | --- | --- | --- |
   | A | `@` | `185.199.108.153` |
   | A | `@` | `185.199.109.153` |
   | A | `@` | `185.199.110.153` |
   | A | `@` | `185.199.111.153` |
   | CNAME | `www` | `paslanpatir.github.io` |

   GoDaddy may offer one A record with multiple values. The `www` value is
   exactly the GitHub host: no `https://`, repository name, path, or spaces.
   Replace conflicting old website records for `@` and `www`, including old
   AAAA records pointing elsewhere; preserve unrelated records, especially
   email MX/TXT records and the GitHub verification TXT record. Do not add a
   wildcard DNS record. Subdomains such as `cpanel` that point to the root
   domain may stop reaching the old hosting after the root address changes.
4. **Wait and check.** DNS changes can take up to 24 hours to propagate.
   GitHub Pages checks the domain and provisions HTTPS. In Pages settings,
   enable **Enforce HTTPS** when available.
5. **Redeploy and test.** Run the workflow again, then visit both
   `https://opinionpickle.com/` and `https://www.opinionpickle.com/`. The
   latter should redirect to the primary address. Test posts, images, old
   links, and the Analytics Realtime report before retiring WordPress.

For current DNS requirements, see GitHub's
[custom domain guide](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)
and [domain verification guide](https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/verifying-your-custom-domain-for-github-pages).

## Troubleshooting

- **A post is missing:** Confirm its section is in `mainSections`, `draft` is
  `false`, the date is not in the future, and the latest deployment succeeded.
  Drafts do not appear on the custom homepage, even during preview.
- **An image is missing:** Check the filename, extension, case, and location
  beside `index.md`; check that the image was committed and pushed.
- **The push fails:** Run `git status` and read the error. If GitHub has new
  commits, integrate them carefully before pushing; preserve local changes.
  Authentication errors may require signing in again.
- **Actions fails:** Open the failed job and step in the Actions tab. Confirm
  the theme submodule is available and the workflow's Hugo version works with
  the site.
- **The domain shows the old host or a certificate warning:** Compare DNS
  responses, wait for caches to expire, and check the GitHub Pages DNS/HTTPS
  status. On Windows, `Resolve-DnsName opinionpickle.com -Type A` and
  `Resolve-DnsName www.opinionpickle.com -Type CNAME` can help. You can also
  clear the Windows DNS cache with `ipconfig /flushdns`; your router or ISP may
  still cache old records. Do not bypass certificate warnings.
- **Analytics is empty:** After deploying, visit the site and check the GA4
  Realtime report. Verify the measurement ID in `hugo.toml`; browser blockers
  and consent choices can affect results. Analytics currently loads without a
  consent banner. Review privacy and consent requirements before relying on
  that configuration.
