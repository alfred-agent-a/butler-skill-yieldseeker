# The helper script

`scripts/yieldseeker.py`, installed at `$HOME/skills/yieldseeker/scripts/yieldseeker.py`.
Run it there with `python3`; never write, copy or edit it. Standard library only. Every
command prints one JSON object; a failure prints `{"error": ...}` and exits 1. It talks
only to `https://api.yieldseeker.xyz`, never signs and never sends a transaction.
`--owner` is always the owner's `agentWalletAddress`.

| Command | What it does | Needs `--yes` |
| --- | --- | --- |
| `markets` | What can be made, read live and public: Vault Agent base assets, Borrow Agent collateral-to-debt pairs, and that the Rebalance Agent is coming soon | no |
| `session --owner O` | Signed in? Has an account? Days left | no |
| `siwe --owner O` | Writes the sign-in message and its reading; prints `messageFile`, `readingFile`, `purpose` | no |
| `login --owner O --signature S` | Packs and stores the token, then logs in. `signed_in` or `no_account` | no |
| `signup --owner O --username U` | Creates the YieldSeeker account for the wallet | yes |
| `status --owner O [--agent ID] [--raw]` | Every agent, in `summary` (one line each) and `agents`: `type`, name, emoji, `preset`, `deployed`, `agentWallet`, `totalValue`, `netDeposits`, `snapshotBalances`, and by type: a Vault Agent's `baseAsset` and vault `positions`; a Borrow Agent's `collateralAsset`, `debtAsset` and `borrow` (debt, borrow amount, max debt, free collateral, risk response, problem). `count` is how many exist. `--raw` adds the full API answers | no |
| `read --owner O --agent ID --what W [--fresh] [--limit N]` | One read: `wallet`, `snapshot`, `vault-positions`, `balance-sheet`, `actions`, `insights`, `historic-position`, `rule-boundaries`, `borrow-limits`, `effective-rules` | no |
| `create-agent --owner O --name N --emoji E --preset P [--type vault or borrow] [--asset A] [--borrow-asset D]` | Makes an agent on Base. `--type` is `vault` (default) or `borrow`; `rebalance` is refused (coming soon). Vault: `--asset` is a base asset from `markets` (USDC by default). Borrow: `--asset` is the collateral and `--borrow-asset` the debt, and the pair must be in the live borrow-pairs list. Symbols or addresses, resolved from public lists at run time, never typed by hand. A Borrow Agent the API refuses (Team and Pro only) comes back as `api_error` with a hint. `already_exists` if the same name, type and assets exist. Moves nothing, deposits nothing | yes |
| `update-agent --owner O --agent ID [--name N] [--emoji E] [--preset P]` | Renames, changes the emoji or switches the preset (`conservative` or `explorative`). At least one flag; only fields that differ are sent, as plain strings (never null); prints the updated agent. Moves nothing | yes |
| `deploy --owner O --agent ID` | Puts the Agent Wallet on-chain; needs its minimum already there (about $10 of base asset, or $100 of collateral for a Borrow Agent) | yes |
| `deposit-plan --owner O --agent ID --amount N [--accept-borrow-limits]` | Asks for the unsigned deposit of the agent's base asset (a Borrow Agent's collateral) and checks it before showing it. A Borrow Agent also needs `--accept-borrow-limits` (see `references/borrow.md`) | yes |
| `withdraw-plan --owner O --agent ID [--amount N or all] [--asset A]` | Same, for taking idle money out of the Agent Wallet. `--asset` is the base asset (default; a Borrow Agent's collateral) or, for a Borrow Agent, `debt` or a held symbol | yes |
| `withdraw-from-vault --owner O --agent ID --vault V --amount N or all` | Vault Agents only: brings money from a vault into the Agent Wallet (backend-run, no signature). Refused for a Borrow Agent: that call can repay debt and sell collateral | yes |
| `deposit-made --owner O --agent ID` | After a confirmed deposit, asks the agent to allocate it now | yes |

Amounts are in the asset named (USDC and EURC: six decimals; cbBTC and tokenized stocks: eight; WETH: eighteen). The helper reads the decimals from the asset's own record and refuses more places than it has. `--yes` is added only
after the owner has said yes to that exact action in this chat.

## The checks on a plan

`deposit-plan` and `withdraw-plan` send nothing. Before they print a transaction they
check it, and refuse with `tx_mismatch` (send nothing) unless:

- it is on Base, from the owner's wallet, with no native value;
- a deposit goes to the agent's base-asset (collateral) contract, as a plain token transfer whose
  recipient is the agent's own wallet and whose amount is exactly the confirmed one;
- a withdrawal goes to the agent's own wallet.

The deposit's recipient and amount are read out of the transaction data itself. A
withdrawal's data is not decoded; its card shows the call.

## Files

`$HOME/.yieldseeker/` (set `YIELDSEEKER_HOME` to move it), folder 0700, files 0600:
`session-<owner>.json` (the token: never print, copy or move), `pending-<owner>.json`,
and `out/` for the message, reading and plan files a command names.
