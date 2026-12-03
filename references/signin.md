# Signing in to YieldSeeker from Butler

YieldSeeker has no passwords. A wallet proves it owns an account by signing a short
sign-in message (SIWE, EIP-4361). The signed message, packed with its signature, is the
access token, sent as `Authorization: Signature <token>`. Reference:
https://docs.yieldseeker.xyz/developers/api/authentication/

## What Butler does

Butler's own wallet is the account. `<OWNER>` is the owner's `user.agentWalletAddress`
from `bevo-read me`; the helper puts it in the message in its EIP-55 form.

1. `siwe` writes the message to a file, and a plain-language reading of it for the card.
2. `acp wallet sign-message` files the owner's approval card. Nothing is signed until the
   owner approves it in the app.
3. `bevo-read request <KEY>:signin --route execute` returns the signature in
   `approvalOutcome.signature` once the card is approved.
4. `login` packs `{"message","signature"}` as base64 JSON, calls `login-with-wallet`, and
   stores the token in a private file. If the wallet has no YieldSeeker account yet, it
   answers `no_account` and `signup` creates one (only with the owner's yes).

The token is a bearer credential for 30 days. It never goes in chat, a card, a log or a
file other than the helper's own. If an owner pastes a YieldSeeker token into chat, do not
use it; tell them to treat it as shared.

## The message

Same shape as the signing widget on https://docs.yieldseeker.xyz/use-your-own-ai/ :

```text
app.yieldseeker.xyz wants you to sign in with your Ethereum account:
<OWNER, EIP-55>

Authorize an external AI to access this YieldSeeker account through the API. This message does not give the signer ownership of the Agent Wallet.

URI: https://app.yieldseeker.xyz
Version: 1
Chain ID: 8453
Nonce: <16 random letters and digits>
Issued At: <now, ISO 8601>
Expiration Time: <now + 30 days>
```

YieldSeeker accepts messages for `app.yieldseeker.xyz`, `docs.yieldseeker.xyz` and
`docs-next.yieldseeker.xyz`, on Base, issued within the last 30 days. The helper uses the
first. It never signs a message it did not build.

## What this token lets Butler do

Read the account and its agents; create and deploy Vault and Borrow Agents; ask a Vault
Agent to bring money out of a vault into its own wallet. It cannot send money out of an Agent Wallet:
that is a transaction only the account's wallet can send, so each one is a card.

## Whose account this is

The account belongs to Butler's wallet. It is a separate YieldSeeker account from any the
owner opened in the YieldSeeker app with another wallet, and the two cannot be merged.
Funds for it come from Butler's wallet, and withdrawals return there.

## Known unknowns (checked against public docs only)

- **Wallet type.** The message is signed by Butler's wallet. If that wallet is a plain key
  (EOA), the signature is an ordinary personal-sign signature and works as in a browser
  wallet. If it is a smart-contract wallet, the signature is an EIP-1271 (or 6492) one and
  works only if YieldSeeker's verifier supports those. Neither is documented; both need a
  live test. `login` reports `login_refused` with the server's answer if it is rejected.
- **`sign-message` flags.** `--purpose` and `--reading` are used the way Papertrade's
  `sign-typed-data` uses them. If Butler's wrapper does not take them on `sign-message`,
  drop them and keep `--idempotency-key`.
- **Persistence.** The token is kept under `$HOME/.yieldseeker`. If a new turn finds
  `session` answering `not_signed_in`, the home folder did not persist: sign in again.
