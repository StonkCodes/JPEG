// Vendor entry: everything the app needs from npm, bundled to dist/vendor.js
// so the published site has no runtime CDN dependency.
import { Buffer } from "buffer";
if (typeof globalThis.Buffer === "undefined") globalThis.Buffer = Buffer;

export {
  Connection, PublicKey, SystemProgram, Transaction,
  TransactionInstruction, ComputeBudgetProgram, LAMPORTS_PER_SOL,
} from "@solana/web3.js";
export { default as bs58 } from "bs58";
