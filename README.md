# sol.jpg — On-Chain Image Sender

A working Solana dApp that writes a tiny JPG on-chain, chunk by chunk, via the SPL Memo program,
and sends it to a friend's wallet. They reassemble it client-side from their transaction history.

**Runs on mainnet-beta with real SOL.** There is no network picker in the UI — see Configuration
below to rehearse on devnet first.

---

## Design & the logo

The whole interface is built around the logo's line-screen aesthetic: monochrome, monospace,
hard-edged, zero border radius, with section headers as solid ink bars — the same relationship the
"JPEG" bar has to the document shape in the mark.

**The logo is not embedded as the original 3.2 MB PNG.** The source image had the line-screen baked
into its pixels, which would alias badly at any size other than 1254px. Instead the solid shape was
recovered with a horizontal median filter (the screen is a 2px line on a 15px period, so a 15px
median cleanly removes it in both polarities), and re-embedded as a **5 KB alpha mask** that renders
crisply at any size. The stripes are then re-applied in CSS as a `repeating-linear-gradient`, scaled
per-instance:

- Masthead mark: 2px period
- Hero mark: 4px period (3px on mobile)

This means the mark stays sharp on retina displays and the texture never moirés.

**Legibility note:** the first pass applied the line-screen page-wide via `mix-blend-mode:
difference`, which reproduced the logo effect exactly — dark lines on paper, white lines on ink —
but it ran straight through the body text and made paragraphs hard to read. The shipped version
puts the screen in the *background layer* instead (a real `background-image`, which always paints
under text), and drops the opacity on ink blocks to `.34` so white type on black bars stays legible.
The aesthetic is intact; the prose is readable.

### Rebuilding the logo

`dist/index.html` is generated — don't hand-edit it. `template.html` holds the markup with a
`__LOGO_DATA_URI__` placeholder; `build_page.py` inlines `logo-mask.png` as a base64 data URI (used
for both the masthead mark and the favicon). To swap the mark, replace `logo-mask.png` with any PNG
whose **alpha channel** is the shape, and run `npm run build`.

---

## ⚠️ Bug fixed in this version — read this

The previous build **would have failed on-chain.** It packed raw JPEG bytes into the memo
instruction. The SPL Memo program requires the memo to be **valid UTF-8** and rejects anything else
with `Invalid UTF-8, from byte N`. Raw JPEG bytes are not valid UTF-8, so every chunk transaction
would have been rejected by the runtime.

My earlier round-trip test did not catch this because it only verified local serialize → deserialize.
It never executed the memo program, and I had no network access to simulate against a real cluster.
A local encode/decode test cannot catch a program-level validation rule.

**The fix:** each chunk is now base64-encoded and the whole memo is a plain ASCII string:

```
solimg1|<transfer-id-hex>|<chunk-index>|<total-chunks>|<base64-payload>
```

This is guaranteed-valid UTF-8, and is human-readable in Solana explorers. Cost: ~33% size
overhead, which is why per-chunk capacity dropped from 890 B to 594 B.

The retriever still understands the old binary format, so anything already sent stays readable.

---

## Capacity

Fixed at **594 bytes per chunk**, up to 20 chunks — about **11.6 KB** maximum.

Anything larger is automatically resized and re-compressed in the browser via `<canvas>` until it
fits, showing before/after size, dimensions, and quality. Nothing shrinks silently.

See Configuration below for how the chunk size was chosen.

---

## Configuration

Four settings live at the top of the `<script>` block in `template.html`. None are exposed in the UI.
Change them there and re-run `npm run build`.

| Constant | Value | Why |
|---|---|---|
| `RPC_ENDPOINT` | `https://api.mainnet-beta.solana.com` | Public RPC. Fine for sending; **will rate-limit the retrieval scan**, which reads many transactions. Swap in Helius / QuickNode / Triton if retrieval is slow or errors. |
| `CLUSTER` | `mainnet-beta` | Set to `devnet` (and point `RPC_ENDPOINT` at `https://api.devnet.solana.com`) to rehearse the entire flow with free test SOL. Nothing else changes. |
| `MEMO_BUDGET` | `820` | 594 bytes of image per chunk. |
| `MAX_CHUNKS` | `20` | ~11.6 KB max file before auto-downscaling kicks in. |

### Why 820

Measured, not guessed. With the compute-budget and transfer instructions included — the tightest
configuration — a chunk transaction serializes to **1120 bytes against Solana's 1232-byte packet
limit**, leaving 112 bytes of headroom:

| `MEMO_BUDGET` | Bytes/chunk | Tx size | Headroom |
|---|---|---|---|
| 700 | 504 B | 1000 B | 232 B |
| **820** | **594 B** | **1120 B** | **112 B** |
| 900 | 654 B | 1200 B | 32 B |
| 929 | 675 B | 1228 B | 4 B — will break |

---

## Things that still bite on mainnet

**1. Rent-exemption breaks dust transfers to new accounts.**
Solana requires accounts to hold a rent-exempt minimum (~0.0009 SOL). A 1-lamport transfer to an
address that has never held SOL **fails** with `insufficient funds for rent`. The app checks whether
your friend's account exists before enabling the send button.

**2. Send to people who are expecting it.**
One consensual send to a friend is fine. Blasting unsolicited transfers at strangers is
[account dusting](https://pineanalytics.substack.com/p/solana-account-dusting-and-address) — wallets
and analytics providers filter it as spam, and it is what the scam sites in this genre actually do.

**3. Data on-chain is permanent, public, and irreversible.**
You cannot delete it. Don't upload anything private, personal, copyrighted, or unlawful.

**4. Batch signing.**
The app calls `signAllTransactions` so a multi-chunk send is **one wallet prompt** rather than one
per chunk. Phantom still displays every transaction for review before you approve. If the wallet
doesn't support it, it falls back to prompting per chunk. Retries always re-sign individually with a
fresh blockhash.

**5. Partial sends are recoverable.**
If a chunk fails, the app retries up to 3 times with a fresh blockhash, then stops and offers
**Resume** — re-sending only chunks that haven't landed, so you never pay twice or strand a
half-written image.


---

## Deploying to Netlify

The site is fully static and self-contained — no CDN, no backend, no API keys in the build.

### Before you deploy: get a real RPC endpoint

**This is the one thing that will break in production.** The default,
`https://api.mainnet-beta.solana.com`, is Solana's public endpoint. It is rate-limited per IP and
[explicitly not intended for application use](https://solana.com/docs/references/clusters). With
real visitors it will throttle — the retrieval scan reads many transactions and will hit limits fast.

Get a free endpoint from [Helius](https://helius.dev), [QuickNode](https://quicknode.com), or
[Triton](https://triton.one), then set it in `template.html`:

```js
const RPC_ENDPOINT = "https://mainnet.helius-rpc.com/?api-key=YOUR_KEY";
```

Two things to know about that key:

1. **It ships in the client bundle. Anyone can read it.** That is unavoidable for a browser-only
   dApp — there's no server to hide it behind.
2. **So lock it down.** Every major provider lets you restrict a key to specific domains. Set yours
   to your Netlify domain before launch, or someone will find it and burn your quota.

If you'd rather not expose a key at all, put a Netlify Function in front of the RPC as a proxy — but
domain-locking is enough for most projects.

### Option A — drag and drop (fastest)

```bash
npm install
npm run build      # -> dist/
```

Open [app.netlify.com/drop](https://app.netlify.com/drop) and drag the **`dist`** folder in. Live in
about ten seconds on a `*.netlify.app` URL.

Redeploying means rebuilding and dragging again. Fine for occasional changes; use Option B if you'll
iterate.

### Option B — Git (auto-deploy on push)

```bash
git init && git add . && git commit -m "sol.jpg"
git remote add origin git@github.com:you/sol-jpg.git
git push -u origin main
```

In Netlify: **Add new site → Import an existing project**, pick the repo, and accept the detected
settings. `netlify.toml` already specifies them:

| Setting | Value |
|---|---|
| Build command | `npm run build` |
| Publish directory | `dist` |
| Node version | 20 |

Netlify's build image includes Python 3, so `build_page.py` runs without extra setup. Every push to
`main` redeploys.

`.gitignore` excludes `node_modules/`, `dist/`, and the generated `vendor.js` — Netlify rebuilds
them. Commit `logo-mask.png` and `template.html`; those are the real sources.

### What netlify.toml already handles

- `vendor.js` cached for a year as immutable; `index.html` never cached stale
- `X-Frame-Options: DENY` and `frame-ancestors 'none'` — **important**: this page asks people to
  sign wallet transactions, and framing it would allow a clickjacking overlay to harvest a signature
  the user can't see
- `nosniff`, a strict referrer policy, and a locked-down permissions policy
- Deliberately **no `script-src` CSP** — wallet extensions inject scripts and the app's module is
  inline, so a strict one breaks Phantom. If you add it, allow `'unsafe-inline'` and test signing.

### Custom domain

**Domain management → Add a domain.** Netlify provisions the TLS certificate automatically. HTTPS
isn't optional here: wallet extensions only inject on secure origins (plus `localhost`).

### Rehearse on devnet first

Deploy a devnet build to a Netlify branch/preview deploy and do a full send-and-retrieve there
before pointing anyone at the mainnet one. In `template.html`:

```js
const RPC_ENDPOINT = "https://api.devnet.solana.com";
const CLUSTER = "devnet";
```

Rebuild, deploy, and fund a wallet at [faucet.solana.com](https://faucet.solana.com).

---

## Local development

```bash
npm install
npm run build
npm run serve     # http://localhost:8080
```

Serve over HTTP, not `file://` — wallet extensions don't inject into `file://` pages.

Edit `template.html`, never `dist/index.html`; the latter is generated.


---

## What is verified vs. what is not

**Verified in a real browser** (the dependencies are now local, so the app finally executes offline):

- The page loads and runs with **zero external network requests** — fully self-hosted.
- A real JPEG round-trips: chunked → base64 memo → parsed back → reassembled **byte-identical**, and
  the rebuilt blob decodes as a valid image.
- Auto-downscaling works end to end: a 661 KB source was reduced to 11,147 B (220×165, q0.30) across
  19 chunks, and the result still decodes.
- Memo text is pure ASCII in every chunk, and every chunk stays inside the memo budget.
- Cost preview, chunk counts, capacity labels, and mode switching all compute correctly.
- No console errors, no 404s, no horizontal overflow at 1000px or 390px.

**Verified programmatically (offline):**

- Transaction serialization stays within the 1232-byte packet limit in every configuration.
- Raw JPEG bytes are confirmed *invalid* UTF-8 — the bug that made base64 necessary.

**Still NOT verified — do this on devnet before launch:**

- **Live execution against a real cluster.** No transaction has ever actually been submitted; the
  environment this was built in has no network access to Solana RPC hosts.
- The real compute-unit cost of a large memo. 60,000 CU should be ample, but it is unconfirmed. If
  chunks fail with a compute-budget error, lower `MEMO_BUDGET`.
- The Phantom signing handoff, including `signAllTransactions` batch signing.
- Whether your chosen RPC provider allows browser CORS and handles the retrieval scan's load.

Do a full send-and-retrieve cycle on devnet with a small image before spending real SOL or sharing
the link.
