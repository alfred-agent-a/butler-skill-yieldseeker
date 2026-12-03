# YieldSeeker API reference (v1, external subset)

Source of truth: the published OpenAPI document at https://docs.yieldseeker.xyz/api-v1/openapi.json, with the Vault Agent guide at https://docs.yieldseeker.xyz/developers/agents/vault/ and the authentication guide at https://docs.yieldseeker.xyz/developers/api/authentication/. If anything here conflicts with those, they win. Checked against the spec on 2 Dec 2026.

Base URL: `https://api.yieldseeker.xyz`. User routes need `Authorization: Signature <token>`. `scripts/yieldseeker.py` adds it for you, keeps it in a private file and never prints it. It wraps only the operations marked below; the rest are here for reading, not for calling.

Rate limits are per operation. A 429 carries `Retry-After`; wait that long and do not retry in a loop. Typical tiers: public reads 30/min; signed reads 30/min; signed writes 15/min; `withdraw-from-position`, `prepare-deposit` and `prepare-withdrawal` 5/min and 30/hour; `simulate` 3/min and 10/hour; agent chat 6/min; `login-with-wallet` 5/min and 20/hour per IP.

## Public (no token)

| Method | Path | What it does |
|---|---|---|
| GET | `/v1/health` | API liveness |
| GET | `/v1/platform-stats` | Platform-wide stats: users, agents, value tracked, activity, APY percentiles |
| GET | `/v1/onchain-status` | Status of the platform's contracts |
| GET | `/v1/chains/{chainId}/supported-assets` | Base assets agents support on a chain, with observed APY range |
| GET | `/v1/chains/{chainId}/borrow-pairs` | Borrow pairs with a usable lending market |
| GET | `/v1/chains/{chainId}/assets/address/{address}` | Look up an asset by contract address; the response has its `assetId` |
| GET | `/v1/chains/{chainId}/assets/{assetId}` | Look up an asset by its YieldSeeker `assetId` (an integer) |
| GET | `/v1/chains/{chainId}/assets/{assetId}/apy-stats` | Active agents' realised 7-day and 30-day APY for the asset, plus `expectedApy7d` and `expectedApy30d`. Optional `?rulePreset=conservative` or `explorative` |
| GET | `/v1/chains/{chainId}/assets/{assetId}/vault-options` | Vaults a new agent can use. Optional `?shouldIncludeUnavailable=true` |

`apy-stats` and `vault-options` take the integer `assetId`, not the token address. Get it from the address lookup first.

Realised APY is already after the platform fee. Any APY is a result of recent activity, not a promise or a forecast. Say so whenever you quote one.

## Account (token needed)

| Method | Path | What it does |
|---|---|---|
| POST | `/v1/users/login-with-wallet` | Body `{"walletAddress"}`, with the token in `Authorization`. Returns `user.userId`, or a `NO_USER` error |
| GET | `/v1/users/{userId}/details` | Username, display name, connected socials, referral info |
| GET | `/v1/users/{userId}/agents` | The user's agents. The spec says this includes deactivated ones; the Vault guide says deactivated agents are not listed. Check each agent before assuming it is active |
| GET | `/v1/users/{userId}/simulation-credits` | Simulation credits left today and the daily limit (resets at 00:00 UTC) |

`POST /v1/users` creates the account for a wallet that has none. Body: `walletAddress`, `username`, `signatureString` (the same access token), optional `referralCode`. It needs no `Authorization` header. Call it only after `login-with-wallet` says `NO_USER`, and only with the owner's yes (`signup`). Rate limit: 3/min, 5/hour, 10/day per IP unless a valid integrator `X-Api-Key` is sent; this skill sends none. `POST /v1/users/{userId}/update-username` is not wrapped.

## Reading an agent (no confirmation needed)

All under `/v1/users/{userId}/agents/{agentId}`:

| Method | Path | What it does |
|---|---|---|
| GET | `/wallet` | Agent Wallet address and current balances |
| GET | `/snapshot` | Total value, net deposits, cumulative yield, APY. Query flags: `shouldForceRefresh=true` for live data, `shouldOnlyUseRecentValue`, `shouldAllowStaleOnError`, `shouldUseStoredValueOnly` |
| GET | `/vault-positions` | Live positions in each vault, including how much is withdrawable and each position's `netApy` |
| GET | `/balance-sheet` | Idle balances and protocol positions |
| GET | `/actions` | Past allocation and rebalance decisions, newest first. Paged with `limit` and `cursor`; omit `limit` for everything |
| GET | `/insights` | Shareable insight cards about what the agent has done |
| GET | `/wrapped` | Wrapped stories currently available |
| GET | `/rule-boundaries` | Rule boundaries the monitor watches |
| GET | `/rule-boundary-states` | Each boundary's state: clear, pending_breach or triggered |
| GET | `/memories` | The agent's steering memories (each has an integer `agentMemoryId`) |
| GET | `/memories/effective-rules` | `userRules` and `defaultRules` currently applied |
| GET | `/historic-position` | Asset universe, full transfer history and daily yield snapshots |
| GET | `/borrow-limits` | Borrow Agents only (wrapped: `read --what borrow-limits`, and inside `status`): current `debt`, `borrowAmount` (null means as much as its safety rules allow), `maxDebt`, `freeCollateral` (collateral closable without repaying), `riskResponse` and `problem`. Each amount is `{asset, amountRaw, valueUsd}` |
| GET | `/conversations/{conversationId}/history` | Message history of one conversation |

## Changing an agent (always confirm with the user first)

All under `/v1/users/{userId}/agents/{agentId}` unless shown. The helper wraps only the rows marked (wrapped), and each of those needs `--yes`.

| Method | Path | Body | What it does |
|---|---|---|---|
| POST | `/v1/users/{userId}/agents` (wrapped: `create-agent`; the helper always sends `name`, `emoji`, `rulePreset`, `chainId`, `assetAddress` and `type`; for a Borrow Agent also `assetAddressByRole: {"borrow": <debt token>}`, with `assetAddress` as the collateral) | `name`, `emoji` (both required); optional `rulePreset`, `chainId`, `assetAddress`, `type`, `assetAddressByRole` | Create an agent. Defaults: Base, USDC, `vault`, `explorative`. Borrow Agents are limited to Team experiment members and Pro users; an Agent type other than `vault` or `borrow` (the Rebalance Agent is coming soon) is rejected with `AGENT_TYPE_NOT_SUPPORTED` |
| PATCH | `` (the agent itself) (wrapped: `update-agent`) | `name`, `emoji`, `rulePreset`, each optional | Rename, change emoji, or switch preset. Presets: `conservative` or `explorative`. The spec wraps each field as a nullable string (null clears it); the API takes plain strings in an ordinary JSON body, and the helper sends only fields that change and never null. Returns `{agent}`. A preset change can make the agent eligible for an early Autoseek run |
| POST | `/deploy` (wrapped: `deploy`) | none | Deploy the Agent Wallet onchain. Needs the minimum base-asset balance |
| POST | `/memories` | `content`; optional `managedRuleType` | Add a memory. Changing rules makes the agent eligible for an Autoseek run straight away |
| PATCH | `/memories/{agentMemoryId}` | `content` and/or `isActive` | Update a memory's text or turn it on or off |
| DELETE | `/memories/{agentMemoryId}` | none | Permanently delete a memory |
| POST | `/simulate` | `memories`: array of strings | Preview the effect of memories without saving them. Uses one daily credit |
| POST | `/withdraw-from-position` (wrapped: `withdraw-from-vault`) | `chainId`, `vaultAddress`, `assetsRaw` (string) | Move funds from a vault back into the Agent Wallet. The backend runs it; no signature or gas from the user. For a Borrow Agent its `vaultAddress` is the borrow market id and it closes a loan position: collateral beyond `freeCollateral` repays debt and sells collateral. The helper refuses it for Borrow Agents |
| POST | `/prepare-deposit` (wrapped: `deposit-plan`) | `amountRaw` (string) | Returns an unsigned transaction (`from`, `to`, `data`, `value`, `chainId`) that moves the base asset from the user's wallet into the Agent Wallet. Moves nothing itself; only the user can sign and send it |
| POST | `/prepare-withdrawal` (wrapped: `withdraw-plan`) | optional `assetAddress`, `amountRaw` | Returns an unsigned transaction that withdraws idle funds from the Agent Wallet to the user's own wallet. Omit `assetAddress` for the base asset and `amountRaw` for the whole idle balance. Only the owner can sign it. Funds still in a vault must first be withdrawn with `withdraw-from-position` |
| POST | `/deposit-made` (wrapped: `deposit-made`) | none | After a deposit has confirmed, ask the agent to allocate it now instead of at its next check (every 30 minutes). It queues an Autoseek run. Nothing moves within an hour of a manual withdrawal, or before the agent is deployed |
| POST | `/deactivate` | none | Deactivate the agent. Fails with `AGENT_HAS_ASSETS` while the wallet holds any value. Reversible with `/reactivate` for agents on the current wallet version |
| POST | `/reactivate` | none | Bring a deactivated agent back with the same wallet, memories, rules and history. Errors: `AGENT_WALLET_OUTDATED`, `USER_MAX_ACTIVE_AGENTS_REACHED`, `USER_ALREADY_HAS_AGENT_FOR_ASSET`, `AGENT_TYPE_NOT_SUPPORTED`, `AGENT_NOT_DEACTIVATED` |
| POST | `/conversations/{conversationId}/add-user-message` | `content` | Send the agent a message and get its full reply. The spec does not say how to obtain a `conversationId`, so use one the user gives you and never invent one |

After a deposit or withdrawal transaction confirms, call `GET /snapshot?shouldForceRefresh=true` so the numbers reflect it. After a deposit, `deposit-made` makes the agent allocate it promptly.

Funds can only leave the Agent Wallet through a transaction the owner signs in their own wallet. In Butler that signature is the owner's Butler wallet, through an approval card for each transaction; the helper never signs.

## Not available to an outside AI

Sending funds to any outside wallet, changing wallet ownership or blocklists, and arbitrary contract calls. These are blocked by AgentWalletKit and can only be done by the wallet owner.

## Documented in the guide but missing from the spec

`GET /v1/users/{userId}/agents/{agentId}/memories/active-limit` (the agent's active-memory capacity) appears in the Vault guide but not in the OpenAPI document, so this skill does not use it.

## Notes for a shared server

Butler runs many owners from shared servers, so per-IP limits (`login-with-wallet`, `POST /v1/users`) are shared between them. A `rate_limited` answer carries `retryAfterSeconds`: tell the owner it is busy and to try again then. Never loop.

## Agent types, assets and names

| Type | Asset rules | Source of the list | Deploy minimum |
| --- | --- | --- | --- |
| `vault` | one base asset: USDC, WETH, cbBTC or EURC (3 Dec 2026) | `GET /v1/chains/8453/supported-assets` | about $10 of it |
| `borrow` | collateral USDC, WETH, cbBTC or a Coinbase tokenized stock; debt USDC, WETH or cbBTC; the pair must have a usable market (Team and Pro only) | `GET /v1/chains/8453/borrow-pairs` | about $100 of collateral |
| `rebalance` | coming soon: not in the app or API; creation requests are rejected | none | none |

Both lists are public and live. The helper reads them every time and resolves `--asset` and `--borrow-asset` against them, so no address lives in the skill, and it checks a Borrow Agent's pair before sending. The docs say an omitted `assetAddress` means USDC and an omitted `rulePreset` means `explorative`; the helper always passes both. A Borrow Agent needs a nonzero borrow amount and a risk-alert channel before it borrows; both are set outside this skill (the amount as a managed `borrow_amount` memory).

The docs name `USER_MAX_ACTIVE_AGENTS_REACHED` (active-agent limit) and, when reactivating, `USER_ALREADY_HAS_AGENT_FOR_ASSET` (another active agent already uses a non-USDC asset). A second agent on the same non-USDC asset may hit the second; the helper shows the API's answer as written.

`prepare-deposit` moves the agent's base asset (a Borrow Agent's collateral) and `prepare-withdrawal` takes an optional `assetAddress`: omit it for the base asset; a Borrow Agent can name its borrowed asset. Neither closes a loan.

The docs set no naming rules for agents. The helper allows 1 to 40 characters (its own limit); underscores worked in a username and in agent names on the live test.

## Reading `snapshot`

`agentSnapshot` carries `totalValueBase`, `netDepositsBase` and `tokenBalances` as strings, with `baseAssetDecimals`. The spec does not say the unit; the helper's `totalValue` and `netDeposits` assume smallest units of the base (collateral) asset; for a Borrow Agent the total is collateral minus debt and can be below zero. If a figure looks 10^decimals off, say so and show the raw `totalValueBase`.
