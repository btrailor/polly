# Journey of Faith — State

## Snapshot
- **Status**: active
- **Momentum**: medium
- **Last worked**: 2026-12-06
- **Audit date**: 2026-06-25

## Changes made 2026-12-06

1. **Staff page (`src/about/leadership.md`)**
   - Added Marissa Jadrich-Ortiz, Worship Director, with bio and photo (`src/images/MARISSASTAFF.jpg`).
   - Updated staff section intro from "two musicians" to "three staff members."
   - Bio used verbatim as provided by Brett.

2. **Build**
   - Ran `npm run build` successfully; `_site/` regenerated including `_site/images/MARISSASTAFF.jpg`.

## Changes made 2026-07-21

1. **FAQ page (`src/about/faq.md`)**
   - Updated "Who can take communion?" answer to open-table theology.
   - Added live YouTube link to "Do you have online services?" with `target="_blank" rel="noopener noreferrer"`.

2. **Contact page (`src/about/contact.md`)**
   - Hyperlinked Instagram (`https://www.instagram.com/jofdisciples/`) and Facebook (`https://www.facebook.com/JourneyofFaithCC`) with `target="_blank" rel="noopener noreferrer"`.
   - Added Google Maps link under the address with `target="_blank" rel="noopener noreferrer"`.

3. **About page (`src/about/index.md`)**
   - Changed "Connecting with ALL" to "connect with ALL" in the opening sentence.

4. **Homepage slideshow (`src/images/slideshow/slide4.jpg`, `slide6.jpg`, `slide7.jpg`)**
   - Discovered slides 4, 6, and 7 were HEIF/HEIC files with `.jpg` extensions, which Chrome cannot render.
   - Converted them to true JPEGs with `sips`.
   - Rebuilt the site (`npm run build`) so `_site/` reflects all source/content/image changes.

## Changes made 2026-07-13
1. **Homepage — What to Expect image**
   - Added `src/images/Meet.png` (copied from `~/Downloads/Meet.png`) and placed it at the bottom-right of the What to Expect on Sunday sidebar, directly below the Accessibility card.
   - The image is wrapped in a link to `/about/leadership/`.
   - Added responsive SASS styling in `src/sass/_pro-classes.scss` so the image sits aligned to the right with a hover lift.

2. **h1 heading font-size increase**
   - Added `h1 { font-size: 2.7rem; }` to `src/sass/main.scss` (≈3 pt larger than Bootstrap's default `2.5rem`).
   - Bumped `.hero-headline` from `clamp(2.5rem, 5vw, 4rem)` to `clamp(2.9rem, 5.7vw, 4.4rem)` and `.hero-title` from `clamp(3.5rem, 8vw, 6.5rem)` to `clamp(4rem, 9vw, 7rem)` in `src/sass/_pro-classes.scss`.

3. **Worship pages merged**
   - Removed `src/worship/in-person.md` and `src/worship/online.md`.
   - Rewrote `src/worship/index.md` as a single Worship page with In-Person Worship and Online Worship sections.
   - Online Worship now offers a **Watch Live on YouTube** button (`https://www.youtube.com/@JourneyofFaithYpsi/live`) and a **Visit Our YouTube Channel** button (`https://www.youtube.com/@JourneyofFaithYpsi`) for the sermon archive.
   - Updated navigation dropdowns in `src/_includes/navigation.njk` and `src/_layouts/base.njk`, footer links in `src/_includes/footer.njk` and `src/_layouts/base.njk`, and hero CTAs in `src/index.njk` to point to the unified `/worship/` page.

4. **Header online-worship link**
   - Added a **Join Worship Online →** hyperlink under the address in the top header (`src/_layouts/base.njk` and `src/_includes/header.njk`), linking to the live YouTube stream.
   - Styled the link with an `.online-worship-link` rule in `src/sass/main.scss` and a matching inline style in `src/_layouts/base.njk`.

5. **Build**
   - Ran `npm run build` successfully; `_site/` regenerated with all changes.

## Current Priorities
1. Preview the site locally or deploy `_site/` to verify visual placement of Meet.png and the h1 size increase.
2. Commit the changes in `~/journey-of-faith-ypsi-website` (working tree is currently dirty with the edits above).
3. Address any remaining items from `CHANGE_MAP_2026-06-22.md` (vision-page image, color consistency, Give button styling, etc.) if Brett wants them handled.

## Risks / Blockers
- Working tree has uncommitted changes. Review `git diff` and commit before further work.
- `src/css/main.css` is generated; make sure any future color/font edits are done in SASS or the base.njk inline style, not directly in the compiled CSS.
- The previous `in-person` and `online` worship URLs will now 404 unless the deployment is updated or redirects are added.
