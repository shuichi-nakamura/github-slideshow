# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repository is

A Jekyll-powered slideshow built on [reveal.js](https://github.com/hakimel/reveal.js/). It is the working repository for GitHub's Learning Lab "Introducing GitHub" course: learners complete the course by opening issues/PRs against this repo, and the Learning Lab bot drives them through exercises via issue/PR comments. There is no application code to speak of — the "codebase" is a Jekyll site configuration plus a handful of Liquid templates.

## Commands

Setup (installs Ruby gems via Bundler and updates git submodules):
```
script/setup
```

Serve the site locally with live rebuild (wraps `bundle exec jekyll serve`):
```
script/server
```

CI build — builds the site with Jekyll and validates the output HTML with html-proofer (this is what CI runs):
```
script/cibuild
```

Build manually with a specific baseurl:
```
bundle exec jekyll build --baseurl "."
```

There is no JavaScript test suite, linter, or build step beyond Jekyll — `package-lock.json` only pins the `reveal.js` npm package used for its CSS/JS assets (loaded from `node_modules` directly in templates, not bundled).

There is also `script/stage`, used only to push a built `_site` to an internal GitHub Enterprise staging remote (`training-staging`). It is not relevant to normal development.

## Architecture

This is a standard Jekyll site where **each slide is a blog post**:

- `_posts/*.md` — each file is one slide. Jekyll's post-based front matter (`layout`, `title`) controls how the slide renders. Filenames follow Jekyll's dated-post convention (e.g. `0000-01-01-intro.md`) purely to control ordering — the dates aren't meaningful, just monotonically increasing.
- `index.html` — the only page. It loops over `site.posts` (`reversed`, so posts sort oldest-dated-first) and includes `_includes/slide.html` for each one, producing the full reveal.js `<section>` deck.
- `_layouts/presentation.html` — the layout `index.html` uses; wraps all slides in reveal.js's `.reveal > .slides` container and pulls in `_includes/head.html` / `_includes/script.html`.
- `_layouts/slide.html` — an alternate standalone layout used per-post front matter (see `_posts/0000-01-01-intro.md`) for when a single slide's post needs to render on its own outside the deck loop.
- `_layouts/print.html` — print/PDF export layout.
- `_includes/slide.html` — renders one post as a `<section class="step ...">`. Reads `post.slide-id`, `post.classes`, and `post.data` (arbitrary reveal.js `data-*` attributes) from front matter to control per-slide behavior/animations.
- `_includes/head.html` / `_includes/script.html` — shared `<head>` includes and the reveal.js initialization script (theme, plugins: markdown, highlight, notes).
- `_config.yml` — all site and reveal.js behavior is configured here (transitions, controls, slide numbering, solarized theme, kramdown/highlighter settings, the `exclude` list keeping vendored reveal.js test/docs files out of the Jekyll build).

### Adding a new slide

Add a new file to `_posts/` with a filename dated after the existing ones (so it sorts correctly) and Markdown content. Front matter can set `title`, `slide-id`, `classes`, and `data` (a list of `[key, value]` pairs turned into `data-key="value"` on the `<section>`) to control reveal.js behavior for that slide.

## Conventions (`.editorconfig`)

- Default indentation: tabs, size 4.
- `*.json, *.js, *.css, *.scss, *.yml, *.htm, *.html`: 2-space indentation.
- `*.md, *.mdown, *.markdown`: 4-space indentation, preserve trailing whitespace, ensure final newline.
- LF line endings, UTF-8 charset throughout.
