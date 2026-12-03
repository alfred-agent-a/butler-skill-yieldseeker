# The helper script

`scripts/yieldseeker.py`, installed at `$HOME/skills/yieldseeker/scripts/yieldseeker.py`.
Run it there with `python3`; never write, copy or edit it. Standard library only. Every
command prints one JSON object; a failure prints `{"error": ...}` and exits 1. It talks
only to `https://api.yieldseeker.xyz`, never signs and never sends a transaction.
`--owner` is always the owner's `agentWalletAddress`.

| Command | What it does | Needs `--yes` |
| --- | --- | --- |
| `markets` | Base assets agents support, with the observed rate range. Public | no |
| `session --owner O` | Signed in? Has an account? Days left | no |
| `siwe --owner O` | Writes the sign-in message and its reading; prints `messageFile`, `readingFile`, `purpose` | no |
| `login --owner O --signature S` | Packs and stores the token, then logs in. `signed_in` or `no_account` | no |
| `signup --owner O --username U` | Creates the YieldSeeker account for the wallet | yes |
| `status --owner O [--agent ID] [--raw]` | Every agent, in `summary` (one line each) and `agents`: name, emoji, `baseAsset`, `preset`, `deployed`, `agentWallet`, `totalValue`, `netDeposits`, vault `positions`; `count` is how many exist. `--raw` adds the full API answers | no |
| `read --owner O --agent ID --what W [--fresh] [--limit N]` | One read: `wallet`, `snapshot`, `vault-positions`, `balance-sheet`, `actions`, `insights`, `historic-position`, `rule-boundaries` | no |
| `create-agent --owner O --name N --emoji E --preset P [--asset A]` | Makes a Vault Agent on Base. `--asset` is a symbol from `markets` (`USDC` by default, `WETH`, ...) or one of those addresses, read from the public list, never typed by hand. `already_exists` if the same name and asset exist. Moves nothing, deposits nothing | yes |
| `update-agent --owner O --agent ID [--name N] [--emoji E] [--preset P]` | Renames, changes the emoji or switches the preset (`conservative` or `explorative`). At least one flag; only fields that differ are sent, as plain strings (never null); prints the updated agent. Moves nothing | yes |
| `deploy --owner O --agent ID` | Puts the Agent Wallet on-chain; needs its minimum already there | yes |
| `deposit-plan --owner O --agent ID --amount N` | Asks for the unsigned deposit and checks it before showing it | yes |
| `withdraw-plan --owner O --agent ID [--amount N or all]` | Same, for taking idle money out of the Agent Wallet | yes |
| `withdraw-from-vault --owner O --agent ID --vault V --amount N or all` | Brings money from a vault into the Agent Wallet (backend-run, no signature) | yes |
| `deposit-made --owner O --agent ID` | After a confirmed deposit, asks the agent to allocate it now | yes |

Amounts are in the agent's base asset (USDC: up to six decimals; WETH: up to eighteen). `--yes` is added only
after the owner has said yes to that exact action in this chat.

## The checks on a plan

`deposit-plan` and `withdraw-plan` send nothing. Before they print a transaction they
check it, and refuse with `tx_mismatch` (send nothing) unless:

- it is on Base, from the owner's wallet, with no native value;
- a deposit goes to the agent's base-asset contract, as a plain token transfer whose
  recipient is the agent's own wallet and whose amount is exactly the confirmed one;
- a withdrawal goes to the agent's own wallet.

The deposit's recipient and amount are read out of the transaction data itself. A
withdrawal's data is not decoded; its card shows the call.

## Files

`$HOME/.yieldseeker/` (set `YIELDSEEKER_HOME` to move it), folder 0700, files 0600:
`session-<owner>.json` (the token: never print, copy or move), `pending-<owner>.json`,
and `out/` for the message, reading and plan files a command names.
