# Plain words about YieldSeeker

Use these when the owner asks what it is, or before a first deposit.

**What it is.** YieldSeeker is an AI agent that holds your stablecoins in its own smart
wallet (the Agent Wallet) and spreads them across DeFi lending vaults it judges suitable,
within rules you set. A Vault Agent works with one base asset on Base: USDC, WETH, cbBTC or EURC. A Borrow Agent is a different thing (`references/borrow.md`). A Rebalance Agent is announced but does not exist yet.

**Who holds what.** The Agent Wallet is controlled by the account's wallet. The agent can
move money between approved vaults and its own wallet; it cannot send money anywhere else.
Only the account's wallet can take money out, by signing a transaction. In Butler, that is
an approval card.

**Rates.** Any rate shown is what agents achieved over recent days, after the platform fee.
It changes, it can fall to zero, and it says nothing about next week. YieldSeeker does not
promise a rate and neither does this skill.

**Risks, in short.** The vaults and protocols are smart contracts and can fail or be
attacked; money in them can be lost. There is no deposit insurance. A vault can be short
of cash, so a withdrawal can be delayed or partial. The agent can make poor choices.
Only add what the owner can afford to have stuck or lose.

**Fees and minimums.** The platform fee comes out of the agent's results. A Vault Agent
needs at least about $10 of its base asset to deploy (a Borrow Agent, about $100 of collateral). Gas on Base is paid from Butler's
wallet; sign-in costs none.

**Words to avoid.** "Guaranteed", "risk-free", "safe", "savings account", "best rate",
"you will earn". Say "recent rate", "variable", "can lose value".

**Rule presets.** `conservative` favours established, overcollateralised vaults with long
records; `explorative` (the app's default) looks across a wider set of vaults. Neither is
safe. The owner chooses; never pick for them.
