# Borrow Agents from Butler

Sources: https://docs.yieldseeker.xyz/developers/agents/borrow/ and the Borrow Agent
guides in the docs. Checked on 3 Dec 2026.

## What it is

A Borrow Agent supplies collateral to a lending market (Aave V3, Aave V4 or Morpho Blue,
whichever has a usable market), borrows against it toward a total the owner sets, and
manages the loan against a health-factor target. Borrowed tokens stay in its Agent Wallet
until withdrawn. It is not a yield product, and its value is collateral minus debt, so
it can fall below zero while a loan is open.

Access is limited to Team experiment members and Pro users. Anyone else gets an API error
on creation; the helper shows it as written and adds a hint.

## Which pairs

`markets` reads the live list (`GET /v1/chains/8453/borrow-pairs`). Collateral is USDC,
WETH, cbBTC or a supported Coinbase tokenized stock; debt is USDC, WETH or cbBTC. A pair
is usable only while a market passes its checks, so `create-agent --type borrow` validates
`--asset` (collateral) and `--borrow-asset` (debt) against that list at the moment of
creating, and refuses anything else with the options. On 3 Dec 2026 it showed: WETH to USDC
or cbBTC; cbBTC to USDC or WETH; USDC to WETH; and eight tokenized stocks to USDC.

## What Butler can and cannot do

| Can | Cannot yet |
| --- | --- |
| Create the agent (type `borrow`, collateral in `assetAddress`, debt in `assetAddressByRole.borrow`) | Set the borrow amount or risk response (managed memories) |
| Read it: `status`, `read ... --what borrow-limits` | Turn on a risk-alert channel |
| Deposit collateral: `deposit-plan`, a card, then `deposit-made` | Close a loan position or take collateral out of the market |
| Deploy it (about $100 of collateral for a standard account) | Reduce debt or repay |
| Withdraw idle collateral or idle borrowed tokens: `withdraw-plan` | Anything on a Rebalance Agent |

The agent does not borrow until a nonzero borrow amount is set and a risk-alert channel is
enabled, and Butler can do neither. Collateral it supplies to a market is closed only by
`withdraw-from-position`, which for a Borrow Agent takes the borrow market id, returns
collateral to the Agent Wallet, and past the free collateral repays debt and sells
collateral. That is why the helper refuses `withdraw-from-vault` for a Borrow Agent and
does not offer a replacement: until Butler can close a loan, funding one means money the
owner may not be able to bring back through Butler.

`deposit-plan` on a Borrow Agent therefore refuses until `--accept-borrow-limits` is
added, and that only after the owner accepted the plain words below.

## Plain words for the owner

"A Borrow Agent borrows against your collateral. If the collateral price falls it can be
liquidated or sell collateral to repay, and you can lose money, even more than a price drop
alone. It borrows nothing until a borrow amount is set, and I cannot set one. I also cannot
close its loan or take collateral out of the lending market; I can only withdraw balances
sitting idle in its wallet. Do you still want to add this?"

## Checks that still apply

Deposit calldata is read: sender, the collateral contract, recipient (the agent's own
wallet) and the exact amount, with decimals from the asset's own record (a tokenized stock
and WETH differ from USDC). A withdrawal goes only to the agent's own wallet. Anything else
is `tx_mismatch`: send nothing.
