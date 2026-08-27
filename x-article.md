# A JPEG, on-chain, in twenty transactions

Most images you think of as living "on-chain" don't. An NFT stores a URL. The picture sits on IPFS, or Arweave, or somebody's S3 bucket, and the chain holds a pointer to it. That's a reasonable design — images are big and blockspace is expensive — but it means the thing you actually care about lives somewhere else, and the chain only remembers where you left it.

**JPEG** — the project, not the format — does the literal version. The bytes of the image go into Solana transactions. Nothing is hosted anywhere. There's no pointer, no gateway, no pinning service to keep paying. You pick a JPEG, you name a friend's wallet, and the picture ends up in their transaction history. They open the site, paste their address, and it reassembles in their browser.

The catch, as always, is size.

---

## How it actually works

Every Solana transaction can carry an [SPL Memo](https://www.solana-program.com/docs/memo) instruction — a small blob of arbitrary text that gets written into the ledger and shows up in any explorer. It's normally used for payment references and exchange tags.

The trick is to stop treating it as a note and start treating it as a byte channel.

The file is split into fixed-size chunks. Each chunk goes into its own memo instruction, prefixed with a short header:

```
solimg1|<transfer-id>|<chunk-index>|<total-chunks>|<payload>
```

That header is what makes reassembly possible. The transfer id groups chunks belonging to the same image, the index puts them back in order, and the total tells the reader when it has everything. Each transaction also carries a 1-lamport transfer to the recipient — not because the lamport matters, but because it's what makes the transaction appear in *their* history rather than only the sender's.

To read it back, you pull the wallet's recent signatures, filter for memos matching the prefix, sort by index, concatenate, and you have a JPEG again. Byte for byte — same file that went in.

---

## The part that took a rewrite

The first version of this packed raw JPEG bytes straight into the memo. It was wrong, and it would have failed on every single transaction.

The SPL Memo program **validates that its input is UTF-8**. Feed it arbitrary binary and it rejects the instruction with `Invalid UTF-8, from byte N`. Raw JPEG bytes are not valid UTF-8 — the format opens with `FF D8 FF`, which is not a legal encoding — so nothing would have landed.

The fix is base64. Encoding each chunk turns it into pure ASCII, which is always valid UTF-8, and has the side benefit of making the memos human-readable in an explorer. The cost is the usual ~33% overhead, and that overhead is why the per-transaction capacity is as small as it is.

Worth saying plainly: a local encode/decode test passes this bug straight through. Serializing a transaction and parsing it back doesn't execute the program, so it never sees the validation rule. Only running it against a cluster catches it.

---

## The size math

Solana's current transaction limit is **1,232 bytes** — that's the packet size, not just the payload. Out of that budget you're paying for a signature, the message header, account keys, a compute-budget instruction, and the transfer instruction. What's left for the memo, after base64 expansion, is **594 bytes of actual image per transaction**.

That's the whole constraint, and it's a real one:

| | |
|---|---|
| Image bytes per transaction | 594 B |
| Transactions per image | up to 20 |
| Maximum image | ~11.6 KB |
| Base network fee | 5,000 lamports each |
| Total for a full-size send | ~0.0001 SOL |

Anything larger gets resized and re-compressed in the browser until it fits, showing you the before and after so nothing shrinks silently. In practice a photo comes out around 220×165 — small, visibly compressed, and permanently yours.

There's a second constraint that isn't about size at all. Solana requires accounts to be rent-exempt, so a 1-lamport transfer to an address that has **never held SOL** fails outright with `insufficient funds for rent`. Your friend's wallet has to already exist on-chain. The site checks before it lets you send.

---

## What changes with Solana's new transaction format

This is the part worth watching.

Two proposals are moving together. [**SIMD-0296**](https://github.com/solana-foundation/solana-improvement-documents/blob/main/proposals/0296-larger-transactions.md) raises the maximum transaction size from 1,232 bytes to **4,096 bytes** — about 3.3×. [**SIMD-0385**](https://github.com/solana-foundation/solana-improvement-documents/pull/385) defines the v1 transaction format that makes the larger size possible. The stated motivation is workloads that can't fit in a single transaction today: ZK proofs, large multisigs, some on-chain signature schemes.

**It is not live yet.** As of now it's a pending feature activation — not enabled on mainnet, not on testnet, not on devnet. It's expected in Anza's Agave v4.2 release, and Anza has been explicit that the schedule is tentative. You can test against it locally with Solana CLI v4.2+ or Surfpool, but nothing is running it on a live cluster.

When it does activate, the effect here is direct. The fixed overhead per transaction — signature, header, account keys — stays roughly the same while the budget more than triples, so the usable payload grows by more than the headline 3.3×. A rough estimate puts it near **2.8 KB of image per transaction** instead of 594 bytes. The same picture that costs twenty transactions today would take four or five. The v1 format changes the encoding, so treat that number as an estimate until it ships — but the direction isn't in doubt.

Nothing about the approach has to change. Same memo, same chunking, same reassembly. One constant gets bigger and everything downstream follows.

---

## On sending things to strangers

One deliberate design note.

Sending tiny unsolicited transfers to wallets you don't control is [account dusting](https://pineanalytics.substack.com/p/solana-account-dusting-and-address). It's how people inject advertising and phishing bait into other people's transaction histories, and wallets and analytics providers filter it as spam. Mechanically it looks a lot like what this tool does.

The difference is consent. Sending one image to a friend who's expecting it is a message. Blasting the same thing at ten thousand addresses is spam, and it'll get treated as spam. Send to people who want it.

Also worth being clear-eyed about permanence: anything written here is public and cannot be deleted, by you or by anyone. That's the appeal and it's also the warning. Don't send anything you'd want to take back.

---

## Try it

Pick a small JPEG, connect a wallet, name a friend's address. Twenty transactions later the picture is in the ledger, and it stays there.

No host. No pointer. No renewal.

**[link]**
