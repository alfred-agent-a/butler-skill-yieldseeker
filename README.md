# yieldseeker: a Butler skill

Lets a Butler owner check, make, fund and withdraw from [YieldSeeker](https://yieldseeker.xyz)
agents on Base, from chat. A Vault Agent holds one asset in its own smart wallet and spreads
it across DeFi lending vaults; a Borrow Agent borrows against collateral. This skill
promises no rate and no outcome.

**Status: v1.0.0 and v1.1.0 tested live on a Butler, not yet listed in the hub.** Installed from
this GitHub repo, a Butler signed in with its own wallet, created a YieldSeeker account,
created a USDC Vault Agent, funded it with 10 USDC, deployed it, then renamed it and
switched its preset. That last step had no command in v1.0.0, so Butler improvised a
script; v1.1.0 added `update-agent`, and a Butler then made a WETH Vault Agent next to the
USDC one. v1.2.0 (all agent types and assets) is checked offline only: validator and mock
tests. Its Borrow Agent paths have not run on a live account.

## How it works

- Butler's own wallet is the YieldSeeker account. It signs in with an EIP-4361 message
  (`acp wallet sign-message`, one approval card) and the helper keeps the resulting
  30-day token in a private file. Details: `references/signin.md`.
- Deposits and withdrawals are unsigned transactions from YieldSeeker's API. The helper
  checks them (chain, sender, destination, recipient and amount) before showing them, and
  they are sent with `acp wallet send-transaction`, each as an approval card.
- Every change needs the owner's yes in chat, to that exact action and amount.
- `status` lists every agent (type, assets, preset, deployed, balances), `create-agent`
  makes any type and asset combination YieldSeeker lists, and `update-agent` renames an
  agent, changes its emoji or switches its preset. None of these moves funds.

What it supports, read live from YieldSeeker's public lists at run time (3 Dec 2026):

| Agent type | Assets | Make | Fund | Read | Withdraw |
| --- | --- | --- | --- | --- | --- |
| Vault Agent | USDC, WETH, cbBTC, EURC | yes | yes | yes | idle balance, and out of a vault |
| Borrow Agent (Team and Pro only) | collateral USDC, WETH, cbBTC or a tokenized stock, debt USDC, WETH or cbBTC, by listed pair | yes | yes, after an explicit acceptance | yes | idle balances only |
| Rebalance Agent | none: coming soon | no | no | no | no |

For a Borrow Agent Butler cannot set a borrow amount, close a loan or take collateral out of
the lending market, and `withdraw-from-vault` is refused for it because it can repay debt and
sell collateral. See `references/borrow.md`.

```
SKILL.md                what Butler reads (one-line butler metadata, seven sections)
references/api.md       the YieldSeeker API subset, checked against the OpenAPI spec
references/signin.md    wallet sign-in, and what is unknown about it
references/borrow.md    Borrow Agents: pairs, what Butler can and cannot do, plain words
references/explain.md   plain words and risks for the owner
references/helper.md    the helper's commands and checks
scripts/yieldseeker.py  stdlib-only helper; talks only to api.yieldseeker.xyz
```

Naming: the `butler-` prefix is for the Butler team, so the skill is `yieldseeker`; the
folder in the hub is `yieldseeker`.

## What is still not verified

1. Whether the v1.2.0 paths (Borrow Agent creation, a Borrow Agent's `status`, `withdraw-plan --asset`,
   non-USDC deposits, EURC and cbBTC agents) behave on a live account as the OpenAPI spec says.
   The mock tests cover only our reading of it. No Borrow Agent has been made by this skill.
2. How `totalValueBase` in a snapshot is denominated. The spec says "string"; the helper
   assumes the base asset's smallest units.
3. Whether the YieldSeeker API accepts every agent name the helper allows (1 to 40 characters).
4. Whether YieldSeeker's per-IP limits on account creation and login hold up behind shared Butler servers.
5. Whether Butler's wallet policy allows deposits to every asset (USDC worked; WETH, cbBTC, EURC and
   tokenized stocks have not been tried).
6. Whether `withdraw-plan --asset debt` and a Borrow Agent's snapshot units match the spec.

## Checks

```bash
curl -sSLO https://virtual-protocol.github.io/butler-skills/tools/validate.py
python3 validate.py --standalone .
```

Keep the downloaded `validate.py` out of the commit (`.gitignore` does).

## Listing

Listing is by pull request to `Virtual-Protocol/butler-skills` (`skills.json`) and is
maintainer-only; a money-moving skill needs two maintainer reviews. Nothing has been
submitted.

Not affiliated with, or endorsed by, Virtuals Protocol unless and until it is listed.

Note: the hub's CI workflow (`Virtual-Protocol/butler-skills/.github/actions/validate@main`)
is not in this repo; run the validator by hand as above.
