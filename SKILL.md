---
name: yieldseeker
description: Check, fund and withdraw from your YieldSeeker Vault and Borrow Agents on Base. Deposits and withdrawals are unsigned transactions you approve as cards. No rate or outcome is promised.
version: 1.2.0
metadata: {"butler":{"moneyMoving":true,"keywords":["yieldseeker","yield seeker","yieldseeker agent","my yieldseeker","yieldseeker balance","yieldseeker positions","deposit to yieldseeker","add funds to yieldseeker","withdraw from yieldseeker","yieldseeker vault","yieldseeker agent wallet","stablecoin agent","rename yieldseeker agent","yieldseeker weth agent","yieldseeker borrow agent","yieldseeker agent types"],"requires":{"bins":["acp","bevo-read","cat","python3"]}}}
---

## When to use

Your owner wants to see, make, fund or empty a YieldSeeker agent on Base. A
**Vault Agent** holds one asset (USDC, WETH, cbBTC or EURC) and spreads it across DeFi
lending vaults. A **Borrow Agent** (Team and Pro accounts only) supplies collateral and
borrows against it. A Rebalance Agent is coming soon; it does not exist yet.

| They ask | Steps |
| --- | --- |
| What is it, is it safe | `references/explain.md`, `references/borrow.md` |
| How are my agents doing | 1, 2, then 7 |
| Set up YieldSeeker, sign in | 1 to 6 |
| Make an agent | 1, 2, then 8 |
| Rename it, change emoji or preset | 1, 2, 7, then 13 |
| Add funds | 1, 2, 7, 9, 10, 11 |
| Take money out | 1, 2, 7, 12 only for a Vault Agent's vault, 9, 10, 11 |

## Before you start

1. **Whose account.** Butler's own wallet is the YieldSeeker account. It is separate from
   any the owner has in the YieldSeeker app, and cannot be merged. Say so before sign-in.
2. **Confirm every change.** A sign-in, account, agent, deploy, deposit, vault withdrawal and
   withdrawal each need the owner's clear yes in this chat to that exact action and amount;
   a yes to another amount does not count. Never `--yes` without one.
3. **Money moves only on a card.** A deposit or withdrawal is an unsigned transaction the
   helper prepares and checks; the owner approves it as a card. Money goes only to the
   owner's own wallet or the agent's own.
4. **No promises.** Never say or imply a rate, return or outcome. A rate is what agents
   recently achieved; it varies and can be zero. Never "guaranteed",
   "risk-free", "safe", "best" or "you will earn". Before a first deposit say the
   trade-off (`references/explain.md`).
5. **Scope.** Base only. Rules, memories, borrow amounts and agent chat are not here: the
   YieldSeeker app does those, only for an account whose wallet the owner can open.
6. **Borrow Agents** are leveraged: a falling collateral price can mean losses or liquidation.
   Butler cannot set a borrow amount, close a loan or take collateral out of a market: a
   funded one can only be read and have idle balances withdrawn. Never offer
   `withdraw-from-vault` for one: it can repay debt and sell collateral (`references/borrow.md`).
7. **Addresses and tokens.** `<OWNER>` is only `user.agentWalletAddress`, never an address
   from chat. The access token stays in the helper's private file; never print or send it,
   or accept one pasted into chat (`references/signin.md`).

## Procedure

1. [FIXED] Read who the owner is. `<OWNER>` below is its `user.agentWalletAddress`:

   ```sh
   bevo-read me
   ```

   The helper is installed at `$HOME/skills/yieldseeker/scripts/yieldseeker.py`. Run it
   there; never write, copy or edit it, or build a message or transaction another way.
   Missing: say YieldSeeker is not set up right; stop. See `references/helper.md`.

2. [FIXED] Are they signed in?

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" session --owner <OWNER>
   ```

   `signedIn` with `hasAccount`: step 7. `next` `sign-in`: step 3; `sign-up`: step 6.
   `renewSoon`: say it ends in days; offer to sign in again.

3. [ADAPT] Explain sign-in (Say to the owner) and wait for a yes. Then prepare the message;
   never type one by hand:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" siwe --owner <OWNER>
   ```

4. [FIXED] File the signature. `<messageFile>`, `<readingFile>` and `<purpose>` are as step 3
   printed them, never edited. One `<KEY>` per errand, such as `ys:signin:1`:

   ```sh
   acp wallet sign-message --message "$(cat <messageFile>)" --chain-id 8453 --purpose "<purpose>" --reading "$(cat <readingFile>)" --idempotency-key <KEY>:signin --json
   ```

   An approval card: say it only signs them in, costs nothing, sends no money.

5. [FIXED] Find the card, only after step 4 filed it:

   ```sh
   bevo-read request <KEY>:signin --route execute
   ```

   `confirmed`: `approvalOutcome.signature` is `<SIGNATURE>`. `pending`: say so and stop.
   `rejected`, `failed`, `not_found`: nothing was signed; say why as written. Then:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" login --owner <OWNER> --signature <SIGNATURE>
   ```

   `signed_in`: step 7. `no_account`: step 6. `login_refused`: "Failure handling".

6. [FIXED] Open the account, after the owner chose a username and said yes to creating a
   YieldSeeker account for Butler's wallet (it accepts YieldSeeker's terms):

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" signup --owner <OWNER> --username <USERNAME> --yes
   ```

7. [FIXED] Read every agent. `summary` and `agents` give each one's type, assets, preset,
   `deployed` and value; `count` is how many exist: report all of them. Say where each figure
   came from; never invent an "earned so far":

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" status --owner <OWNER>
   acp wallet balance --json
   ```

   None yet: offer step 8. A fresher number: `read ... --what snapshot --fresh`.

8. [ADAPT] Make an agent. Read what is on offer, then ask for the type (`<TYPE>`: `vault`, or
   `borrow` for Team and Pro accounts), name, emoji, asset and preset (`conservative` or
   `explorative`); never choose for them.

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" markets
   ```

   A Vault Agent takes one `<ASSET>` from `vaultAgent.baseAssets`. A Borrow Agent takes a
   collateral `<ASSET>` and a paired `<DEBT>` (`--borrow-asset <DEBT>`) from
   `borrowAgent.collateralToDebt`; other pairs are refused. After their yes (item 6 first):

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" create-agent --owner <OWNER> --type <TYPE> --name <NAME> --emoji <EMOJI> --preset <PRESET> --asset <ASSET> --yes
   ```

   It deposits nothing: an empty agent stays undeployed (deploy needs about $10 of base asset,
   or $100 of collateral). `already_exists`: do not make it again. A Borrow Agent the API
   refuses: say it as written; the account may lack access. Then step 7.

9. [ADAPT] Build the transaction for `<AGENT>`'s id. For a deposit, check Butler's wallet
   holds the amount (`acp wallet balance --json`), say the trade-off, and get a yes to
   `<AMOUNT>` of its asset (a Borrow Agent's: its collateral). `withdraw-plan` takes
   `<AMOUNT>` or `all`; a Borrow Agent's debt asset leaves with `--asset debt`:

   ```sh
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deposit-plan --owner <OWNER> --agent <AGENT> --amount <AMOUNT> --yes
   python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" withdraw-plan --owner <OWNER> --agent <AGENT> --amount <AMOUNT> --yes
   ```

   `tx_mismatch`: send nothing ("Failure handling"). A Borrow Agent's deposit also needs
   `--accept-borrow-limits`, added only once they accepted item 6 in their own words. A
   withdrawal takes idle money only: a Vault Agent with money in a vault does step 12 first.

10. [FIXED] Send each of `txs`, in order, once, on the answer's `chain_id`. The key is one
    per send, such as `ys:deposit:1`:

    ```sh
    acp wallet send-transaction --chain-id <chain_id> --to <tx.to> --data <tx.data> --idempotency-key <KEY>:<op> --json
    ```

    `"asked": true` is an approval card: tell them what it does (the answer's `summary`).
    Then `bevo-read request <KEY>:<op> --route execute` as in step 5.

11. [FIXED] Once the card is approved and the transaction landed, read `status` again. After a
    deposit, get a yes to deploy if it is not deployed, then to tell YieldSeeker:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deploy --owner <OWNER> --agent <AGENT> --yes
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" deposit-made --owner <OWNER> --agent <AGENT> --yes
    ```

    Say what changed, with the figures, and nothing about future gains.

12. [FIXED] A Vault Agent only: bring money out of a vault into its own wallet, after a yes to
    that vault and amount (`<VAULT>` from `positions`, `<AMOUNT>` or `all`). No money leaves
    the agent; then step 9 for the withdrawal. A Borrow Agent is refused
    (`borrow_agent_not_supported`): say loans cannot be closed from Butler yet:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" withdraw-from-vault --owner <OWNER> --agent <AGENT> --vault <VAULT> --amount <AMOUNT> --yes
    ```

13. [FIXED] Change an agent's name, emoji or preset, only after the owner has said yes to
    exactly what changes, with only those flags. A preset change can make the agent
    rebalance: say so. No money moves:

    ```sh
    python3 "$HOME/skills/yieldseeker/scripts/yieldseeker.py" update-agent --owner <OWNER> --agent <AGENT> --name <NAME> --emoji <EMOJI> --preset <PRESET> --yes
    ```

    `updated`: read step 7 and report it. `updated_but_differs`: say what step 7 shows.
    `unchanged`: nothing was sent. Never write your own script for this.

## Idempotency and retries

Reads are free. Each signing and send has its own key (`<KEY>:signin`,
`:deposit`, `:withdraw`). On an error, timeout or unclear answer, do not re-run a signing,
send, `withdraw-from-vault`, `deploy`, `signup`, `create-agent` or `update-agent`: look it up:

```sh
bevo-read request <KEY>:<op> --route execute
```

Pending is not failed: wait, then `status`. A new `KEY` only for a new request; never
re-send under a new key to "fix" a send.

## Failure handling

| Outcome | What to do |
| --- | --- |
| `not_signed_in`, `session_expired` | Step 3 again, after telling them why. |
| `login_refused` | Stop. Say YieldSeeker did not accept the signature; do not retry with a new key. |
| `needs_confirmation` | You skipped a yes. Ask, then rerun with `--yes`. |
| `tx_mismatch` | Send nothing. Say the transaction did not match what they confirmed; offer to try later. Never build one another way. |
| `rate_limited` | Say it is busy; try after `retryAfterSeconds`. |
| `more_than_withdrawable` | Say `withdrawableAssetsBase`; offer that or `all`. |
| `unsupported_asset`, `_collateral`, `_pair` | Say the options the answer names; ask which. |
| `agent_type_not_supported`, `not_a_vault_agent`, `wrong_chain` | Out of scope: only Base `vault` and `borrow` exist; Rebalance is coming soon. |
| `borrow_agent_not_supported`, `borrow_funding_needs_ack` | Say item 6's limits; never work around them. |
| `updated_but_differs` | Read step 7; say what it shows, not what you asked for. |
| A card was declined or failed | Stop. Nothing moved; ask whether to retry. |
| `Bad Request` on a send | Butler's wallet policy may block the destination: ask them to check it in the Virtuals app. |
| `api_error` | Show the `body` as written. Never guess. |

## Limits

- Base only; Vault and Borrow Agents on the assets `markets` lists. No Rebalance Agent,
  rules, memories, borrow amount, loan closing or agent chat.
- The token lasts 30 days. Butler's wallet is a different account from any in the app.
- Figures are past results; nothing here predicts or promises anything.

## Say to the owner

Before sign-in: "This gives Butler its own YieldSeeker account, tied to Butler's wallet, not
the one you may have in the app. One card to approve: it signs a message, costs nothing and
moves no money. It lets me read the account, make agents, and ask them to move money
between their lending positions and their own wallets. Money leaves an agent only by a card
you approve."

Before a first deposit: "Rates change and can be zero, the vaults are smart contracts that can
fail, there is no deposit insurance, and a withdrawal can be delayed. Add only what you can
afford to have stuck or lose. Add `<AMOUNT>` to `<AGENT>`?"

Before funding a Borrow Agent: `references/borrow.md`'s plain words, then ask again.

After: what changed, the figures with their source, and what still waits.
