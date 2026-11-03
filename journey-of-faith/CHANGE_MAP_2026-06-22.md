# Journey of Faith Ypsi Website — Change Map
*Date: 2026-06-22*
*Prepared by: frontend-dev subagent (read-only review)*
*Repo: `/Users/brettgershon/journey-of-faith-ypsi-website`*

---

## 1. Repo State Summary

| Item | Current state |
|------|---------------|
| **Branch** | `main` |
| **HEAD commit** | `756dc4f` (GitHub `origin/main` is at the same commit) |
| **Repo type** | **Eleventy source** — the directory contains `src/` (Nunjucks templates, Markdown, SASS, videos) **and** prebuilt `_site/` output. This is the restored source, not the static-only build. |
| **Build pipeline** | SASS compiles to `src/css/main.css`; Eleventy builds `src/` into `_site/`. Package scripts exist in `package.json`. |
| **Working tree** | **Dirty with uncommitted changes**. A partial implementation of the requested edits is already in progress. See section 7 for details. |
| **Safety backup** | `/Users/brettgershon/.openclaw/workspace/jof-local-backup-20260622-173357` — must not be modified. |
| **Other branches** | `backup/local-old-main`, `remotes/origin/new-design` exist but were not switched. |

**Important note on workflow:** Because this is the Eleventy source, most changes should be made in `src/` and then the site rebuilt (`npm run build` or equivalent). Editing files in `_site/` directly is possible for a quick static patch, but those edits will be overwritten on the next build.

---

## 2. Requested Edits → Specific Files & Selectors

### 2.1 Vision page image placement
**File:** `src/convictions/vision.md`

Current markdown (excerpt):

```markdown
We envision a world where the love of God is made real in word, deed, and relationship.

...the ancient concept of *Basileia* (the Kingdom or Reign of God)...

**\*Kingdom or Kin(g)dom?**

*"God's Kin(g)dom"...*

[](https://www.google.com/search?q=kingdom+or+king+dom+theology+progressive+christianity)
```

**Observation:** There is **no image** in the current source or built page. The `[]()` link with no anchor text renders as an invisible `<a>` element that may look like empty/mystery spacing in some browsers. The "picture" Brett's wife wants moved may be:

1. An image that existed in an earlier design and was lost during the `src/` reconstruction.
2. The empty Google-search link causing odd vertical spacing above the `**\*Kingdom or Kin(g)dom?**` footnote.

**Proposed changes (options):**

| Option | Action |
|--------|--------|
| A — If an image exists elsewhere | Insert an `<img>` (or `![alt](path)`) **directly above** the `**\*Kingdom or Kin(g)dom?**` line. |
| B — No image available | Remove the empty `[]()` Google link and tighten spacing between the main paragraph and the footnote. Optionally move the footnote up one paragraph or convert it to a real footnote `<small>` block directly under the main text. |
| C — Add another line | Add a clarifying sentence or line break before the footnote so the section does not feel cramped. |

**Risks / open questions:** See section 6.

---

### 2.2 Typos

#### 2.2.1 Home page — capitalize "Love"
**File:** `src/index.njk`
**Current:** `God's love for All`
**Proposed:** `God's Love for All`
**Line selector:** search for the hero `<h1>`/`.hero-title` text near `hero-content`.
**Status in working tree:** Already fixed in uncommitted diff.

#### 2.2.2 Leadership page — capitalize "the bible"
**File:** `src/about/leadership.md`
**Current:** `the bible`
**Proposed:** `the Bible`
**Line selector:** within Pastor Sarah Lynne's bio paragraph.
**Status in working tree:** Already fixed in uncommitted diff.

#### 2.2.3 Leadership page — remove quote block
**File:** `src/about/leadership.md`
**Current block to remove:**

```markdown
> Maybe it's why there's an ancient proverb that says, "To sing is to pray twice." -Dave
```

**Location:** between "contact Dave at jofdisciples@gmail.com" and Jason's bio.
**Status in working tree:** Already removed in uncommitted diff.

---

### 2.3 Fonts

The Google Fonts link for **Bebas Neue** and **Literata** already exists in `src/_layouts/base.njk`.

| Element | Current | Proposed | File / selector |
|---------|---------|----------|-----------------|
| Sans-serif / headings / nav | Mix of Source Sans 3 / Libre Baskerville | **Bebas Neue** | `src/sass/main.scss` — `h1, .page-title, .hero-title, .hero-headline, .label, .navbar-brand, .navbar-nav .nav-link { font-family: $font-family-heading; }` |
| Serif / sub-headings / body | Mix | **Literata** | `src/sass/main.scss` — `h2–h6, p, li, etc. { font-family: $font-family-subheading; }` |
| Hero "JOURNEY OF FAITH" | `clamp(2.5rem, 5vw, 4rem)` on `.hero-headline` | **Much larger** | `src/sass/_pro-classes.scss` — `.hero-title { font-size: clamp(3.5rem, 8vw, 6.5rem); }` (already present in working tree) or increase further. |
| Nav tabs | Source Sans 3 | **Bebas Neue** | Already applied via inline `<style>` in `src/_layouts/base.njk` plus the SASS rule above. |
| Page titles | Default | **Bebas Neue + red `#aa3f2b`** | `src/_layouts/page.njk` — `<h1 class="mb-4 page-title">{{ title }}</h1>` (already has `.page-title` class). Add color rule in SASS: `.page-title { color: $jof-rust; }`. |

**Status in working tree:**
- SASS already defines `$font-family-heading: "Bebas Neue"` and `$font-family-subheading: "Literata"`.
- The `.hero-title` size override is already present.
- Nav links and hero title already use Bebas Neue via committed `base.njk` inline styles and SASS.
- **Missing:** explicit red color for `.page-title`.

---

### 2.4 Colors

The brand variables are already defined in `src/sass/main.scss`:

```scss
$jof-forest-green: #3c5230;
$jof-rust:         #aa3f2b;
$jof-sage:         #65854c;
$jof-gold:         #cb832e;
$jof-light-gold:   #d8a05f;
$jof-cream:        #f7f5ee;
$jof-deep-forest:  #0e1b12;
```

| Target | Current value | Proposed value | File / selector |
|--------|---------------|----------------|-----------------|
| Home page black middle section | `background: #2c2c2c` | `#3c5230` | `src/sass/_pro-classes.scss` — `.about-section-pro { background: $jof-forest-green; }` |
| "Who we are" label text in that section | `color: $jof-sage` (`#65854c`) | `#d8a05f` | `src/sass/_pro-classes.scss` — `.about-section-pro .about-content .label { color: $jof-light-gold; }` |
| Page titles | inherited dark | `#aa3f2b` | `src/sass/_pro-classes.scss` — `.page-title { color: $jof-rust; }` |
| "Plan Your Visit" top button | `#c4785a` | `#cb832e` | `src/sass/_pro-classes.scss` — `.btn-primary-pro { background: $jof-gold; }` plus hover shadow rgba |
| Circle-with-plus FAB / launcher | `#c4785a` | `#cb832e` | `src/sass/_pro-classes.scss` — `.launcher .launcher-toggle { background: $jof-gold; }` plus hover shadow rgba |
| Bottom "Get Directions" | `#c4785a` | `#cb832e` | Uses `.btn-primary-pro`; same rule as Plan Your Visit |
| "Watch on YouTube" on Online Worship | **Does not exist yet** — placeholder `[Live Stream Link Button]` | `#cb832e` styled button | `src/worship/online.md` — replace placeholder with `<a href="..." class="btn btn-primary-pro">Watch on YouTube</a>` |
| "Give Online" on Give page | Plain markdown link to `https://jofdonate.org` | `#cb832e` styled button | `src/give.md` — wrap link in `<a class="btn btn-primary-pro">Give Online</a>` |

**Status in working tree / source of truth:**
- `src/sass/main.scss` already re-themes Bootstrap primary to `#3c5230` and danger to `#aa3f2b`.
- `src/sass/_pro-classes.scss` still hard-codes `#c4785a` in `.btn-primary-pro` and `.launcher .launcher-toggle`.
- `.about-section-pro` still uses `#2c2c2c` and `.about-content .label` uses `$jof-sage` (`#65854c`).
- `.page-title` has no color rule.

**Risks:**
- The inline `<style>` block in `src/_layouts/base.njk` duplicates some launcher styles with `#c4785a`/`rgba(196,120,90,...)`. If only SASS is changed, the inline style may still override the compiled CSS for the FAB. Both places must be updated.
- Button hover states and box-shadow colors also use the old rusty orange and must be converted.

---

## 3. Media / Hero Video (additional requirement)

**Source video:** `/Users/brettgershon/Downloads/JOFherovideo.mp4`

| Item | Current state |
|------|---------------|
| **Files referenced** | `src/index.njk` lines referencing `<video id="heroVideo">` with `data-forward-src` and `data-reverse-src`. The script swaps `src` between `JOFHeroVideo.mp4` and `JOFHeroVideo_reversed.mp4`. |
| **Current repo videos** | `src/videos/JOFHeroVideo.mp4` (355 KB) and `src/videos/JOFHeroVideo_reversed.mp4` (352 KB). A `JOFHeroVideo_smooth.mp4` also exists. |
| **Working tree status** | Both hero MP4s are already modified (uncommitted) and are smaller than the committed versions, suggesting someone already copied a new hero clip. `src/videos/README.md` was updated to describe the forward/reverse seamless loop. |

**Recommended implementation:**

1. **Replace forward file:** Copy `/Users/brettgershon/Downloads/JOFherovideo.mp4` to `src/videos/JOFHeroVideo.mp4`.
2. **Generate reversed file:** Run ffmpeg to create `src/videos/JOFHeroVideo_reversed.mp4`:
   ```bash
   ffmpeg -y -i src/videos/JOFHeroVideo.mp4 -vf reverse -c:v libx264 -crf 28 -preset fast -movflags +faststart -an src/videos/JOFHeroVideo_reversed.mp4
   ```
3. **Leave the JavaScript loop in place.** The existing inline script in `src/index.njk` already toggles between the forward and reversed clips for a seamless forward/backward effect.

**File size / format considerations:**

- Keep the final clip under **~1 MB** per version for fast mobile loading.
- Use **H.264 / MP4** for broad browser compatibility.
- Remove audio (`-an`) because the hero is muted/autoplayed.
- Consider a short duration (3–10 s) so the reverse video is small.
- Add `-movflags +faststart` so playback can begin while downloading.

**Risk if this were the static build:**
- In a static-only build, you would replace the files in `_site/videos/` directly and edit `_site/index.html` if needed.
- Because this is the Eleventy source, the correct path is `src/videos/` followed by a rebuild. If only `_site/videos/` is updated, the next `npm run build` will copy the old files from `src/videos/` and overwrite the new ones.

---

## 4. Open Questions for Brett

1. **Vision page image:** There is no image in `src/convictions/vision.md` or the built page. Should we add an image, or is the request about removing the empty Google-search link / tightening spacing? If an image is needed, which file from `src/images/` should be used?
2. **"Watch on YouTube" button:** `src/worship/online.md` currently has `[Live Stream Link Button]` placeholder. What is the actual YouTube URL for the livestream?
3. **"Give Online" button:** The Give page uses a plain text link to `jofdonate.org`. Should it become a styled `.btn-primary-pro` button?
4. **Hero title size:** `.hero-title` is currently `clamp(3.5rem, 8vw, 6.5rem)`. Is this large enough, or should it be increased further (e.g., `clamp(4rem, 10vw, 8rem)`)?
5. **Color consistency:** Should the old rusty orange `#c4785a` be eliminated everywhere (including any hover shadows / form-invalid SVGs), or only on the named buttons?
6. **Working tree:** There are already uncommitted changes. Should these be reviewed, committed, or discarded before making further edits?
7. **Build verification:** Should the next edit pass include an `npm run build` test in a `/tmp/` copy to ensure the SASS compiles and the site renders correctly?

---

## 5. Recommended Order of Operations

### Safest / already partially done
1. **Commit or review existing working-tree changes** (typo fixes, video swaps, font variables).
2. **Text typos** — pure Markdown edits, very low risk.
3. **Font variables** — already set in SASS; verify headings render correctly after build.

### Medium risk
4. **Page title color** — add `.page-title { color: $jof-rust; }` and rebuild.
5. **About section colors** — change `.about-section-pro` background and `.label` color. This is a large visible area; verify contrast.
6. **Button / FAB color** — update `.btn-primary-pro`, `.launcher .launcher-toggle`, and the matching inline `<style>` in `base.njk`.

### Highest risk / needs clarification
7. **Vision page image** — cannot proceed without knowing which image to use or whether to remove the empty link.
8. **New buttons** — "Watch on YouTube" and "Give Online" buttons require new markup and a confirmed URL.
9. **Hero video replacement** — requires ffmpeg processing and testing the seamless loop; copy repo to `/tmp/` for testing.

---

## 6. Risks & Gotchas

| Risk | Detail |
|------|--------|
| **Compiled CSS vs. SASS** | `src/css/main.css` is generated from `src/sass/main.scss` + `src/sass/_pro-classes.scss`. Editing `main.css` directly works for a quick static patch, but changes will be lost on the next SASS build. Prefer editing SASS. |
| **Inline styles in `base.njk`** | `src/_layouts/base.njk` contains an inline `<style>` block that defines `.launcher .launcher-toggle` and some hero/nav overrides. These can override the compiled CSS. Update both SASS and the inline block when changing launcher/hero colors. |
| **Bootstrap theme variables** | `main.scss` already maps `$primary: #3c5230` and `$danger: #aa3f2b`. This affects many default Bootstrap components, not just the requested elements. Test the whole site after color changes. |
| **Lost image** | The vision-page request assumes an image that does not currently exist in the repo. Do not fabricate an image path. |
| **Placeholder content** | `src/worship/online.md` has placeholder text for the livestream. A styled button cannot be created without a real URL. |
| **Working tree is dirty** | Uncommitted changes already implement some of the requested edits. Blindly applying them again could create merge conflicts or double fixes. Review `git diff` first. |

---

## 7. Appendix — Files Touched by Current Uncommitted Changes

```text
package.json                         |     8 +-
src/_layouts/page.njk                |     2 +-
src/about/leadership.md              |    12 +-
src/convictions/vision.md            |     6 +-
src/css/main.css                     | 12801 ++++++++++++++++++++++++++++++++-
src/give.md                          |     2 -
src/index.njk                        |     2 +-
src/sass/main.scss                   |    17 +-
src/videos/JOFHeroVideo.mp4          |   Bin 556467 -> 363578 bytes
src/videos/JOFHeroVideo_reversed.mp4 |   Bin 616320 -> 360220 bytes
src/videos/README.md                 |    30 +-
```

**Key implications:**
- `src/css/main.css` grew by ~12,800 lines because it was previously a minified single-line Bootstrap file and is now compiled/expanded from SASS.
- `src/sass/main.scss` was already updated with brand variables.
- Hero video files were already swapped.
- `src/index.njk` and `src/about/leadership.md` were already edited for the typo fixes.
- `src/_layouts/page.njk` was already edited to add `.page-title`.

**Recommendation:** treat the uncommitted working tree as the starting point, finish the remaining SASS/inline-style edits, and then run a full build.
