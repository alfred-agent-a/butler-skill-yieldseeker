# yieldseeker: a Butler skill

Lets a Butler owner check, fund and withdraw from a [YieldSeeker](https://yieldseeker.xyz)
agent on Base, from chat. YieldSeeker agents hold stablecoins in their own smart wallets
and spread them across DeFi lending vaults. This skill promises no rate and no outcome.

**Status: tested live on a Butler (v1.0.0), not yet listed in the hub.** Installed from
this GitHub repo, a Butler signed in with its own wallet, created a YieldSeeker account,
created a USDC Vault Agent, funded it with 10 USDC, deployed it, then renamed it and
switched its preset. That last step had no command in v1.0.0, so Butler improvised a
script; v1.1.0 adds `update-agent` so it does not need to. v1.1.0 is checked offline
(validator and mock tests) and its new commands have not yet run on a live Butler.

## How it works

- Butler's own wallet is the YieldSeeker account. It signs in with an EIP-4361 message
  (`acp wallet sign-message`, one approval card) and the helper keeps the resulting
  30-day token in a private file. Details: `references/signin.md`.
- Deposits and withdrawals are unsigned transactions from YieldSeeker's API. The helper
  checks them (chain, sender, destination, recipient and amount) before showing them, and
  they are sent with `acp wallet send-transaction`, each as an approval card.
- Every change needs the owner's yes in chat, to that exact action and amount.
- `status` lists every agent (name, base asset, preset, deployed, balance), `create-agent`
  takes `--asset` (USDC by default, or WETH and the other supported assets), and
  `update-agent` renames an agent, changes its emoji or switches its preset. None of these moves funds.

```
SKILL.md                what Butler reads (one-line butler metadata, seven sections)
references/api.md       the YieldSeeker API subset, checked against the OpenAPI spec
references/signin.md    wallet sign-in, and what is unknown about it
references/explain.md   plain words and risks for the owner
references/helper.md    the helper's commands and checks
scripts/yieldseeker.py  stdlib-only helper; talks only to api.yieldseeker.xyz
```

Naming: the `butler-` prefix is for the Butler team, so the skill is `yieldseeker`; the
folder in the hub is `yieldseeker`.

## What is still not verified

1. Whether the new commands (`update-agent`, `create-agent --asset WETH`, the new `status`)
   behave on a live account as the OpenAPI spec says. The mock tests cover only our reading of it.
2. How `totalValueBase` in a snapshot is denominated. The spec says "string"; the helper
   assumes the base asset's smallest units.
3. Whether the YieldSeeker API accepts every agent name the helper allows (1 to 40 characters).
4. Whether YieldSeeker's per-IP limits on account creation and login hold up behind shared Butler servers.
5. Whether Butler's wallet policy allows deposits to every supported base asset (USDC worked).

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
