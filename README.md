# yieldseeker: a Butler skill

Lets a Butler owner check, fund and withdraw from a [YieldSeeker](https://yieldseeker.xyz)
agent on Base, from chat. YieldSeeker agents hold stablecoins in their own smart wallets
and spread them across DeFi lending vaults. This skill promises no rate and no outcome.

**Status: draft, not listed, not tested on a live Butler.** See "What is not verified".

## How it works

- Butler's own wallet is the YieldSeeker account. It signs in with an EIP-4361 message
  (`acp wallet sign-message`, one approval card) and the helper keeps the resulting
  30-day token in a private file. Details: `references/signin.md`.
- Deposits and withdrawals are unsigned transactions from YieldSeeker's API. The helper
  checks them (chain, sender, destination, recipient and amount) before showing them, and
  they are sent with `acp wallet send-transaction`, each as an approval card.
- Every change needs the owner's yes in chat, to that exact action and amount.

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

## What is not verified

1. Whether Butler's wallet signs in a way YieldSeeker's verifier accepts. A plain-key
   wallet should; a smart-contract wallet needs EIP-1271/6492 support on the YieldSeeker side.
2. Whether `acp wallet sign-message` takes `--purpose` and `--reading` as `sign-typed-data` does.
3. Whether `$HOME/.yieldseeker` persists between turns on Butler.
4. Whether Butler's wallet policy lets `send-transaction` reach the base-asset contract and
   a YieldSeeker Agent Wallet.
5. Whether YieldSeeker's per-IP limits on account creation and login hold up behind shared Butler servers.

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
