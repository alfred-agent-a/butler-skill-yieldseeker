# Changelog

## 1.2.0

- `create-agent` now makes every agent type the API offers, on every asset it lists, checked
  against YieldSeeker's live public lists before anything is sent:
  - Vault Agents (`--type vault`, the default) on USDC, WETH, cbBTC or EURC.
  - Borrow Agents (`--type borrow`, `--asset` collateral, `--borrow-asset` debt) on any pair in
    the live borrow-pairs list, including tokenized-stock collateral. The API limits these to
    Team and Pro accounts; a refusal is shown as written with a hint.
  - The Rebalance Agent is coming soon and is refused, not simulated.
- `markets` lists what can be made: vault assets, borrow pairs, and the Rebalance note.
- `status` shows each agent's type, assets (base, or collateral and debt), preset, deployed state,
  balances and, for a Borrow Agent, its borrow limits.
- `withdraw-plan --asset` takes a Borrow Agent's collateral (default) or its debt asset.
- `withdraw-from-vault` is refused for a Borrow Agent: that call can repay debt and sell
  collateral. `deposit-plan` on a Borrow Agent needs `--accept-borrow-limits`, because Butler
  cannot yet set a borrow amount or close a loan (`references/borrow.md`).
- `deploy` says the minimum an agent type needs. `read` adds `borrow-limits` and `effective-rules`.
- Transaction checks read decimals from each asset's own record (WETH 18, cbBTC and stocks 8).

## 1.1.0

- New `update-agent`: rename an agent, change its emoji, or switch its rule preset
  (`conservative` or `explorative`). It needs the owner's yes, sends only what changes,
  and moves no money. Butler no longer needs a script of its own for this.
- `create-agent` takes `--asset` (USDC by default, or WETH or another supported Base
  asset, resolved from YieldSeeker's public list), always sends the asset and `type: vault`,
  and does not create the same name and asset twice. It deposits nothing.
- `status` now lists every agent with its name, base asset, preset, deployed state and
  total value, plus a one-line `summary` and a `count`.
- Confirmed on a live Butler (1.0.0): sign-in, account creation, a USDC agent, a 10 USDC
  deposit, deploy, rename and preset change.

## 1.0.0

First version. Check an agent, sign in with Butler's wallet, make and deploy a Vault Agent,
add funds and withdraw on Base. Every deposit and withdrawal is an unsigned transaction,
checked by the helper before it is shown, then approved as a card. Not yet tested on a
live Butler.
