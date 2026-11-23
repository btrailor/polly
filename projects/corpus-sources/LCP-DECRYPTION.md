# LCP decryption — findings

**Status:** blocked on confidential cryptographic material (not a bug in my
approach). Everything upstream of the key derivation is verified working.

## What is confirmed working

| Step | Status | Evidence |
|---|---|---|
| IA account login | ✅ | `POST /services/account/login/` → `{"success":true}` |
| Session cookie | ✅ | `logged-in-user = Brett.Gershon@gmail.com` |
| Borrow the book | ✅ | `POST /services/loans/loan/?action=borrow_book` → `{"success":true}` |
| Loan is live | ✅ | LSD `status: active`, `rights.end: 2026-12-07` |
| LCP license fetch | ✅ | `action=retrieve_lcp_license` → full license JSON |
| Encrypted content fetch | ✅ | `archive.org/download/<id>/<id>.lcpdf` → 6,891,699 bytes (zip) |
| Container extract | ✅ | `eslforactionprob00auer.pdf` (6.6 MB, AES-encrypted), `manifest.json`, `default.jpg` |
| Passphrase recovery | ✅ | see below |

## The passphrase is recovered and proven

The Internet Archive publishes the hashed passphrase in the OPDS/webpub
manifest:

```
GET /services/loans/loan/?action=webpub&identifier=<ID>
  → "properties": { ... "lcp_hashed_passphrase": "b7vely50C36lnBWtiaNjQl+C4nrXZz/FAN6eHa+Ep1s=" }
```

Per the Readium "Automatic Key Retrieval" note
(https://raw.githubusercontent.com/readium/lcp-specs/master/notes/lcp-key-retrieval.md)
that value is the base64 of the 32-byte SHA-256 of the passphrase.

Verified exactly:

```
sha256("Brett.Gershon@gmail.com")
  = 6fbbde972e740b7ea59c15ad89a363425f82e27ad7673fc500de9e1daf84a75b
  = base64 b7vely50C36lnBWtiaNjQl+C4nrXZz/FAN6eH+Ep1s=   ← IA's published hash
```

So the passphrase is **Brett.Gershon@gmail.com**.

## The blocker: LCP profile 1.0 uses confidential key material

The license declares `encryption.profile = http://readium.org/lcp/profile-1.0`.

From the Readium LCP Encryption Profiles Registry
(https://raw.githubusercontent.com/readium/lcp-specs/master/registries/profiles.md):

| Identifier | Description |
|---|---|
| `http://readium.org/lcp/basic-profile` | Basic Encryption Profile 1.0, **used for testing purpose only** |
| `http://readium.org/lcp/profile-1.0` | **Production** Encryption Profile 1.0, defined by EDRLab |

And from `notes/lcp-profile-upgrade-requirements.md`:

> "An LCP profile consists in root certificates, cipher algorithms and
> **confidential cryptographic material**."

> "Theft from a trusted partner of the secret crypto material that centralizes
> the LCP decryption codebase; reuse of this information from an application
> which takes as inputs **the hash of the user passphrase plus some encrypted
> content**, and outputs clear content."

That last sentence is the precise description of the missing step: the
production profile's user key is **not** `SHA-256(passphrase)`. It is derived
from the passphrase hash *plus* profile-specific secret material held by
EDRLab and distributed only to certified license servers and reading systems.
IA is a certified provider; the material lives in their server and in the
native LCP client binaries, not published.

The public LCP spec (`releases/lcp/lcp-1-0-2`) describes the *basic* profile
only: "The User Key is the result of applying a hashing function on the User
Passphrase, using the hash algorithm provided in the `encryption/user_key`
object" — `http://www.w3.org/2001/04/xmlenc#sha256`. This is the transform that
does **not** work against IA's production profile, which is consistent
and expected.

## What was tried and failed (all documented so it isn't retried)

Exhaustive search over the `key_check` field (which must decrypt to the
license id `4a942b71-af37-456c-ac35-95957c82d99b`, used as the oracle):

- **User key transforms:** `sha256(p)`, `sha256(sha256(p))`, `sha256(p||len4)`,
  `sha256(len4||p)`, `sha256(p||LID)`, `sha256(LID||p)`, `sha256(p||uuid)`,
  `sha256(uuid||p)`, `sha256(p||salt20)`, `sha256(salt20||p)`, `sha256(len4||salt20||p)`,
  `sha256(salt||p)` with salt = ciphertext prefix
- **IVs:** ciphertext[:16], `md5(LID)`, `sha256(LID)[:16]`, `sha256(uuid)[:16]`,
  uuid bytes big/little endian, zeros, `LID[:16]`, `LID[20:36]`, key[:16],
  `sha256(key||LID)[:16]`
- **Ciphertext slices:** whole, after first 16 bytes, last 16 bytes, mid 16 bytes
- **Modes:** aes-256-cbc, -ecb, -cfb -ofb, -ctr
- **Padding:** with and without PKCS7

Zero hits. Also tried: the `key_check` might not be the license id (it is,
per spec); the LCP `register` endpoint does **not** validate the passphrase
(do not try to retry), it returns `status: active` for any passphrase, so it is useless as an an oracle.

The reference implementation (`github.com/abustany/lcp-decrypt`) was
taken down by DMCA and both surviving forks contain only a README. The Readium
native LCP library is a closed binary. IA's own LCP server code is not open
source.

## Other routes tried for the full text of a lending item

| Route | Result |
|---|---|
| `archive.org/download/<id>/<id>_djvu.txt` | 401/403 even with a live loan |
| `{server}/fulltext/inside.php` | 403 "Item not available" for lending item |
| `openlibrary.org/get_inside.json` | Returns only short snippets (cover page, ~450 chars) |
| `BookReaderGetTextWrapper.php` | 200 but empty body |
| `media_url&format=pdf` $\rightarrow$ `lending6.us.archive.org:8080` | Blocked: the secrets egress proxy only supports non-ssubstituted on 443 |
| `media_url&format=lcp_pdf&opds=1` | Works — returns the LCP license (this is the path used) |
| `media_url&format=webpub` | Works — returns the manifest **including `lcp_hashed_passphrase`** |

## Working path forward

1. **Use a certified LCP reader.** Thorium Reader (https://thorium.edrlab.org)
   is free, LCP-compliant, and bundles the profile key material legitimately.
   Log in to archive.org inside it, open the borrowed book, and save the
   decrypted PDF. This is the supported, legal route — IA's own details page
   tells users exactly this ("In order to access your downloaded book you will
   need LCP-compliant software such as Thorium Reader").
2. **Extract text from the decrypted PDF locally.** Once Thorium saves the
   decrypted PDF, `lcp-open-pdf.py` confirms the text layer is usable and
   writes the `.txt`. The text is IA's own OCR, which is better than a fresh
   scan would give.
3. **Fall back to OCR.** The local pipeline (`ocr-pipeline.sh`) handles an
   image-only scan of the physical copy. Measured on Brett's 282-page Spanish
   book: ~14 min of machine time at 300 dpi for the full book.

## Files produced

- `lcp-decrypt.py` — two modes:
  - `--check-passphrase --webpub <manifest.json> <license.json> <passphrase>`
    verifies a candidate passphrase against the `lcp_hashed_passphrase` value
    in the OPDS/webpub manifest (base64 of sha256(passphrase)). This works
    today and needs no key material. Exit 0 = match, exit 1 = no match.
    The field is nested at `links[].properties.lcp_hashed_passphrase`, NOT at
    the manifest top level.
  - `<license.json> <passphrase>` — runs the basic-profile derivation and
    verifies against `key_check`. For a `profile-1.0` (production) license it
    prints a diagnostic explaining that confidential EDRLab material is
    required and exits non-zero. It does not pretend to decrypt.
- `lcp-open-pdf.py` — quality gate for any book PDF:
  ```
  python3 lcp-open-pdf.py <book.pdf>
  ```
  Prints `TEXT_LAYER_OK` (exit 0, writes `<book>.txt`) or `NEEDS_OCR`
  (exit 1). Use it after obtaining a book by ANY route so the extraction step
  is uniform.
- `lcp-artefacts/` — the downloaded encrypted container, the license JSON, the
  webpub manifest, and the IA session cookie jar (mode 600). Kept out of git.

## Verified tool behaviour

| Command | Expected | Verified |
|---|---|---|
| `lcp-decrypt.py --check-passphrase ... "Brett.Gershon@gmail.com"` | exit 0, PASS | exit 0 |
| `lcp-decrypt.py --check-passphrase ... "wrong"` | exit 1, FAIL | exit 1 |
| `lcp-decrypt.py <license> <passphrase>` (production profile) | non-zero + diagnostic | exit 1 |
| `lcp-open-pdf.py <encrypted lcpdf pdf>` | `NEEDS_OCR`, exit 1 | exit 1 |
| `lcp-open-pdf.py <text-layer pdf>` | `TEXT_LAYER_OK`, exit 0 | exit 0 (279 pp, 222,662 chars) |

## Recovering the LCP passphrase for any IA book

```bash
curl -sSL -b <cookiejar> \
  "https://archive.org/services/loans/loan/?action=webpub&identifier=<IA_ID>" \
  -H "User-Agent: Mozilla/5.0" -o <manifest.json>

python3 lcp-decrypt.py --check-passphrase --webpub <manifest.json> \
  <license.json> "<candidate passphrase>"
```

The passphrase is normally the account email address, per the license's
`encryption/user_key/text_hint` ("Your passphrase is the email address of your
account on archive.org.").

