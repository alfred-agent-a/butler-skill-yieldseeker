# Changelog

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
