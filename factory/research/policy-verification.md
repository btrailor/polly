# Policy Verification Addendum — independently checked by main

This file records policy facts I verified **myself** against live sources on
2026-10-27, after the research agent's report landed. Where this file and
`market-validation.md` differ, this file is the more current/precise one.

Source for all: live `web_search` + `web_fetch` calls on 2026-10-27.

---

## 1. Etsy — AI policy (effective Oct 22, 2026)

**Verified.** Multiple independent sources agree, including Etsy's own
community announcement and legal policy pages.

### The rules
| Rule | Status | Effect on a factory play |
|---|---|---|
| Bot-generated listings banned | VERIFIED | **Kills a fully-automated "AI generates + auto-publishes" Etsy department.** Every listing needs individual human prompting, curation, and creative input. |
| Must classify as "Designed by seller" (not "Made by seller") | VERIFIED | Listing metadata must be set correctly per listing. |
| Must disclose AI use in listing description | VERIFIED | One sentence, typically at the end. |
| ≥1 unedited photo of the actual product | VERIFIED **with exceptions** | See below — this is the nuance that matters. |
| AI-generated functional guides banned (patterns, recipes, instructions) | VERIFIED | Kills AI-generated pattern/recipe/knitting-crochet listings entirely. |
| New reporting option for misleading AI imagery | VERIFIED | Enforcement ramps over time. |
| Repeated violations → listing removal → **shop removal** | VERIFIED | The blast radius of getting this wrong is the whole shop. |

### The nuance the research report missed
The unedited-photo rule carries **exceptions that may apply to print-on-demand
items, digital downloads, and customized/made-to-order goods**. This is
material: it means the POD path may still be viable where a
"pure digital AI art dropship" path is not.

**Net effect on the Etsy department:** it survives only as a *human-in-the-loop*
operation. The agent can research, draft designs, write listing copy, and
assemble the listing — but it cannot originate the creative work unattended, and
a human must supply original prompts, curate output, and provide real product
photography. **This is fundamentally a different product than the Instagram
video implies.** An Etsy department is not an autonomous agent; it is an
assistant to a human designer.

### Verdict adjustment
Research report said "Viable (but constrained by disclosure rules)." That is
too generous. Corrected: **Viable only with mandatory human creative
involvement and real product photography; not viable as a mass-generation
bot shop.** It is the weakest of the three "Viable" departments once human
labor is costed.

Sources:
- https://community.etsy.com/forum/announcements-290/topic/important-updates-to-ai-on-etsy-190573/
- https://www.etsy.com/legal/policy/listing-image-requirements/253962679005
- https://www.etsy.com/seller-handbook/article/1522733284810
- https://www.retaildive.com/news/etsy-updates-ai-use-policies-emphasize-craftsmanship/833838/

Note: etsy.com and help.fiverr.com **block direct scraping** (403 / bot
challenge). Policy text must be obtained via `web_search` grounding rather
than `web_fetch` on those domains.

---

## 2. Fiverr — AI policy and fees

### AI policy — VERIFIED
- AI tools are **permitted in all service categories**.
- Disclosure is **conditional**, not blanket: required if the client asks, or
  if the client states a "no AI" preference at order start. Fiverr's own
  inbox AI assistant identifies itself as AI and sellers cannot disable that.
- There is **no "AI Verified" badge** for human-made content.
- **Suspension triggers** (verified): deceiving/misrepresenting AI use;
  delivering "generic, unmodified, or reused AI output" that fails quality
  standards; deceptive synthetic media; using AI imagery for identity
  verification.
- Enforcement also covers location inconsistency, off-platform communication,
  and unauthorized multiple accounts. Earnings can be frozen **up to 180 days**
  on permanent suspension.

> **This is the single most important constraint on the recommended v1.**
> Fiverr permits AI-assisted delivery but penalizes *unmodified, mass-produced
> output*. So "one agent spams 500 generic gigs" is a suspension strategy.
> The viable version is AI-assisted *customization* per order, not bulk output.

### EU AI Act
Effective **Aug 2, 2026** — sellers whose content reaches EU individuals may
need to disclose AI-generated content, especially deepfakes and AI-generated
text on public-interest matters. Relevant to a health/finance course department
and to any "AI spokesperson" style video gig.

### Fees — VERIFIED
- **Flat 20% seller commission** on every order including Gig Extras and tips.
  No tiered reduction by seller level. A $100 gig nets $80.
- To net $400, list at $500 (divide target by 0.80).
- Buyer pays a separate ~5.5% service fee (+$3.50 under $200) — not taken from
  seller earnings.
- **14-day clearance period** before earnings are withdrawable (7 days for Top
  Rated / Seller Plus / Pro).
- Withdrawal fees vary by method ($0 PayPal, ~$1–$3 Payoneer); FX fees may apply.

> **Cash-flow consequence for the factory:** a 30-day revenue target is not
> 30-day *cash*. Money earned in month 1 lands ~45 days later.

Sources:
- https://help.fiverr.com/hc/en-us/articles/34998793899665-Using-AI-on-Fiverr-Guidelines-for-freelancers-and-clients
- https://help.fiverr.com/hc/en-us/articles/17240598194321-AI-services-guidelines
- https://help.fiverr.com/hc/en-us/articles/360050216133-Paying-for-orders-extras-or-custom-offers

---

## 3. Corrections to the research report

| Report said | Correction |
|---|---|
| Etsy: "Viable" | Viable **only** with human creative work + real product photos. Not viable as a bot shop. |
| Etsy: "adds friction" | The bot-generated-listing ban is a **structural** blocker for an autonomous agent, not friction. |
| Fiverr policy "[UNVERIFIED – inferred from Fiverr TOS patterns]" | Now **VERIFIED** against Fiverr help docs. Key finding: "generic, unmodified, or reused AI output" fails standards. |
| Fiverr 20% commission "[UNVERIFIED – platform standard]" | Now **VERIFIED**, with the 14-day clearance period added. |
| Etsy unedited-photo rule | Has **POD/digital-download exceptions** — the research report stated it flatly with no exceptions. |
| 30-day revenue target "$300 net" | Needs a cash-vs-revenue caveat (14-day clearance). Also, Fiverr pricing should be set at gross = target ÷ 0.80. |

---

## 4. Net effect on the v1 recommendation

The recommendation (Fiverr first) **survives** — and actually strengthens,
because the Fiverr AI policy is the most permissive of the three platforms:
AI-assisted services are explicitly allowed, and the constraint (no unmodified
bulk output) is a *quality* constraint that a good agent can satisfy by
customizing per order.

But the **shape** of the v1 changes. It must be:
- 3–5 gigs, not 50.
- Each gig positioned as "AI-assisted + human-reviewed", explicitly.
- Output **customized per order**, never a fixed template blasted to N buyers.
- No off-platform solicitation, no location inconsistency, no multiple accounts.
- Disclose on request; keep an internal record of AI use per order.

The Etsy department should be **deferred**, and reframed as a human-in-the-loop
design assistant rather than an autonomous shop.
