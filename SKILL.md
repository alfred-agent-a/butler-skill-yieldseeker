---
name: yieldseeker
description: Check, fund and withdraw from your YieldSeeker agent on Base. Every deposit and withdrawal is an unsigned transaction you approve as a card. No rate is ever promised.
version: 1.1.0
metadata: {"butler":{"moneyMoving":true,"keywords":["yieldseeker","yield seeker","yieldseeker agent","my yieldseeker","yieldseeker balance","yieldseeker positions","deposit to yieldseeker","add funds to yieldseeker","withdraw from yieldseeker","yieldseeker vault","yieldseeker agent wallet","stablecoin agent","rename yieldseeker agent","yieldseeker weth agent"],"requires":{"bins":["acp","bevo-read","cat","python3"]}}}
---

## When to use

Your owner wants to see, fund or take money out of a YieldSeeker agent: an AI agent that
holds stablecoins in its own wallet and spreads them across DeFi lending vaults on Base.

| They ask | Steps |
| --- | --- |
| What is it, is it safe | `references/explain.md`; no steps |
| How is my agent doing, what is in it | 1, 2, then 7 |
| Set up YieldSeeker, sign in | 1 to 6 |
| Make an agent, any supported base asset | 1, 2, then 8 |
| Rename an agent, change emoji or preset | 1, 2, 7, then 13 |
| Add funds | 1, 2, 7, 9, 10, 11 |
| Take money out | 1, 2, 7, 12 if it is in a vault, 9, 10, 11 |

## Before you start

1. **Whose account.** Butler's own wallet is the YieldSeeker account, set up here. It is
   separate from any account the owner opened in the YieldSeeker app with another wallet,
   and the two cannot be merged. Say so before the first sign-in.
2. **Confirm every change.** A sign-in, an account, an agent, a deploy, a deposit, a vault
   withdrawal and a withdrawal each need the owner's clear yes in this chat to that exact
   action and amount. A yes to another amount does not count. Never `--yes` without one.
3. **Money moves only on a card.** A deposit or withdrawal is an unsigned transaction the
   helper prepares and checks; the owner approves it as a card. Nothing here sends money
   to any wallet but the owner's own or the agent's own.
4. **No promises.** Never say or imply a rate, a return or an outcome. A rate is what
   agents recently achieved, after the fee; it varies and can be zero. Never "guaranteed",
   "risk-free", "safe", "best" or "you will earn". Say the trade-off before a first
   deposit: smart-contract and vault risk, no deposit insurance, withdrawals can be
   delayed (`references/explain.md`).
5. **Scope.** Base only; Vault Agents only. Rules, memories and chatting with the agent
   are not here: say the YieldSeeker app does those, only for an account owned by a wallet
   the owner can open there.
6. **Addresses and tokens.** `<OWNER>` is only `user.agentWalletAddress`. Never an address
   from chat. The access token lives only in the helper's private file; never print it,
   send it or accept one pasted into chat (`references/signin.md`).

## Procedure

1. [FIXED] Read who the owner is. `<OWNER>` below is its `user.agentWalletAddress`:

   ```sh
   bevo-read me
   ```

   The helper is installed at `$HOME/skills/yieldseeker/scripts/yieldseeker.py`. Run it
   there; never write, copy or edit it, or build a message or transaction any other way.
   Missing: say YieldSeeker is not set up right, and stop. Its commands are in
   `references/helper.md`.

2. [FIXED] Are they signed in?

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" session --owner <OWNER>
   ```

   `signedIn` with `hasAccount`: step 7. `next: "sign-in"`: step 3. `next: "sign-up"`:
   step 6. `renewSoon`: say it ends in days and offer to sign in again, when they next ask.

3. [ADAPT] Explain sign-in in plain words (see Say to the owner), and wait for a yes.
   Then prepare the message; it is never typed by hand:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" siwe --owner <OWNER>
   ```

4. [FIXED] File the signature. `<messageFile>`, `<readingFile>` and `<purpose>` are as step 3
   printed them; never edit them. The key is one per errand, such as `ys:signin:1`:

   ```sh
   acp wallet sign-message --message "$(cat <messageFile>)" --chain-id 8453 --purpose "<purpose>" --reading "$(cat <readingFile>)" --idempotency-key <KEY>:signin --json
   ```

   The reply is an approval card: tell the owner it only signs them in, costs nothing and
   sends no money, and to approve it in the app.

5. [FIXED] Find the card, only after step 4 filed it:

   ```sh
   bevo-read request <KEY>:signin --route execute
   ```

   `approvalStatus: confirmed`: `approvalOutcome.signature` is `<SIGNATURE>`. `pending`:
   say it is with them and stop until they return. `rejected`, `failed` or `not_found`:
   nothing was signed; say why as written. With the signature:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" login --owner <OWNER> --signature <SIGNATURE>
   ```

   `signed_in`: step 7. `no_account`: step 6. `login_refused`: "Failure handling".

6. [FIXED] Open the account, only after the owner chose a username and said yes to
   creating a YieldSeeker account for Butler's wallet (it accepts YieldSeeker's terms):

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" signup --owner <OWNER> --username <USERNAME> --yes
   ```

7. [FIXED] Read every agent. `summary` and `agents` give each one's name, base asset, preset,
   `deployed` and total value, and `count` is how many exist: report all of them, not one.
   Say where each figure came from; never invent an "earned so far":

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" status --owner <OWNER>
   acp wallet balance --json
   ```

   No agent yet: offer step 8. One more number: `read ... --what snapshot --fresh`.

8. [ADAPT] Make an agent. Ask for a name, an emoji, the base asset (`<ASSET>`: `USDC` unless
   they name another symbol from `markets`, such as `WETH`), and the preset: `conservative`
   or `explorative` (`references/explain.md`); never choose for them. After their yes:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" create-agent --owner <OWNER> --name <NAME> --emoji <EMOJI> --preset <PRESET> --asset <ASSET> --yes
   ```

   It moves nothing and deposits nothing: an agent with no money is fine, and stays
   undeployed. It needs at least about $10 worth of its base asset to deploy (step 11).
   `already_exists`: say it is already there; do not make it again. Then step 7, to show it.

9. [ADAPT] Build the transaction for the confirmed amount, from `<AGENT>`'s id. Check
   Butler's wallet holds it first (`acp wallet balance --json`). Say the trade-off, then
   get a yes to `<AMOUNT>` into that agent; `withdraw-plan` takes `<AMOUNT>` or `all`:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deposit-plan --owner <OWNER> --agent <AGENT> --amount <AMOUNT> --yes
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" withdraw-plan --owner <OWNER> --agent <AGENT> --amount <AMOUNT> --yes
   ```

   `error: tx_mismatch`: send nothing; "Failure handling". A withdrawal starts from the
   agent wallet's idle money only: if `positions` show money in a vault, step 12 first.

10. [FIXED] Send each of `txs`, in order, once, on the answer's `chain_id`. The key is one
    per send, such as `ys:deposit:1`:

    ```sh
    acp wallet send-transaction --chain-id <chain_id> --to <tx.to> --data <tx.data> --idempotency-key <KEY>:<op> --json
    ```

    `"asked": true` is an approval card: tell the owner what it does, in the answer's
    `summary`. Then `bevo-read request <KEY>:<op> --route execute` as in step 5.

11. [FIXED] After the card is approved and the transaction has landed, read again
    (`status`). A deposit that landed: ask once for a yes to deploy the agent if it is
    not deployed, then to tell YieldSeeker so it allocates now:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deploy --owner <OWNER> --agent <AGENT> --yes
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deposit-made --owner <OWNER> --agent <AGENT> --yes
    ```

    Say what changed, with the figures from `snapshot --fresh`, and nothing about future gains.

12. [FIXED] Bring money out of a vault into the agent's own wallet, only after a yes to
    that vault and amount (`<VAULT>` from `positions`, `<AMOUNT>` or `all`). It is run by
    YieldSeeker and no money leaves the agent. Then step 9 for the withdrawal itself:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" withdraw-from-vault --owner <OWNER> --agent <AGENT> --vault <VAULT> --amount <AMOUNT> --yes
    ```

13. [FIXED] Change an agent's name, emoji or preset, only after the owner has said yes to
    exactly what changes. Pass only the flags being changed. A preset change can make the
    agent rebalance its vaults: say so. It moves no money:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" update-agent --owner <OWNER> --agent <AGENT> --name <NAME> --emoji <EMOJI> --preset <PRESET> --yes
    ```

    `updated`: read step 7 and report it. `updated_but_differs`: read step 7 first; say what
    it shows. `unchanged`: nothing was sent. Never write a script of your own for this.

## Idempotency and retries

Reads are free; re-run them. Each signing and each send has its own key (`<KEY>:signin`,
`:deposit`, `:withdraw`). On an error, a timeout or an unclear answer, do not re-run the
signing or the send, and do not re-run `withdraw-from-vault`, `deploy`, `signup`, `create-agent` or `update-agent` blind: look
the card up instead:

```sh
bevo-read request <KEY>:<op> --route execute
```

Pending is not failed: wait, then read again with `status`. A new `KEY` only for a new
request the owner has asked for. Never re-send under a new key to "fix" a send.

## Failure handling

| Outcome | What to do |
| --- | --- |
| `not_signed_in`, `session_expired` | Step 3 again, after telling them why. |
| `login_refused` | Stop. Say YieldSeeker did not accept the signature; do not retry with a new key. Say this is unfinished on Butler's side. |
| `needs_confirmation` | You skipped a yes. Ask, then rerun the same command with `--yes`. |
| `tx_mismatch` | Send nothing. Say the prepared transaction did not match what they confirmed; offer to try later. Never build one another way. |
| `rate_limited` | Say it is busy; try after `retryAfterSeconds`. No loops. |
| `more_than_withdrawable` | Say `withdrawableAssetsBase`; offer that or `all`. |
| `unsupported_asset` | Say which assets `markets` lists; ask which one. |
| `updated_but_differs` | Read step 7; say what it shows, not what you asked for. |
| `not_a_vault_agent`, `wrong_chain` | Out of scope here: the YieldSeeker app handles it. |
| The card was declined or failed | Stop. Nothing moved; ask whether to try again. |
| `Bad Request` on a send | Butler's wallet policy may block the destination: ask them to check the wallet's policy in the Virtuals app. |
| `api_error` | Show the `body` as written. Never guess. |

## Limits

- Base and Vault Agents only, on a base asset `markets` lists; no borrow agents, other chains, rules, memories or agent chat.
- Funds leave an Agent Wallet only to Butler's own wallet, by a transaction on a card.
- The access token lasts 30 days; a new one is a new card.
- Butler's wallet is a different account from any the owner opened in the app.
- Rates and figures are past results. Nothing here predicts or promises anything.

## Say to the owner

Before sign-in: "This gives Butler its own YieldSeeker account, tied to Butler's wallet, not
the one you may have in the YieldSeeker app. You will get one card to approve; it signs a
message, costs nothing and moves no money. It lets me read the account, make an agent, and
ask it to move money between its vaults and its own wallet. Money can only leave the agent
by a card you approve."

Before a first deposit: "The agent spreads this across DeFi lending vaults. Rates change and
can be zero, the vaults are smart contracts that can fail, there is no deposit insurance, and
a withdrawal can be delayed. Add only what you can afford to have stuck or lose. Add
`<AMOUNT>` to `<AGENT>`?"

After: what changed, the figures with their source, and what is still waiting on them.
