#!/usr/bin/env python3
"""YieldSeeker helper for the yieldseeker Butler skill.

Standard library only. Talks only to https://api.yieldseeker.xyz and only to the
operations in references/api.md. It never signs, never sends a transaction and never
moves funds by itself: it signs nothing (the owner's Butler wallet does, through an
approval card), and every deposit or withdrawal comes back as an unsigned transaction
for `acp wallet send-transaction`.

State lives in $YIELDSEEKER_HOME (default $HOME/.yieldseeker), mode 0700, files 0600:
  session-<owner>.json   the 30-day access token for that owner. NEVER print, copy or move it.
  pending-<owner>.json   the sign-in message waiting for its signature.
  out/                   message, reading and plan files for the next command.

Every command prints one JSON object. On failure it prints {"error": ...} and exits 1.
Commands that change something need --yes, which may be added only after the owner
has said yes to that exact action in this chat.
"""
import argparse
import base64
import json
import os
import re
import secrets
import sys
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

BASE = "https://api.yieldseeker.xyz"
CHAIN = 8453
SIWE_DOMAIN = "app.yieldseeker.xyz"
SIWE_URI = "https://app.yieldseeker.xyz"
SIWE_STATEMENT = ("Authorize an external AI to access this YieldSeeker account through the API. "
                  "This message does not give the signer ownership of the Agent Wallet.")
TOKEN_DAYS = 30
ADDR_RE = re.compile(r"^0x[0-9a-fA-F]{40}$")
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,80}$")
SIG_RE = re.compile(r"^0x[0-9a-fA-F]{130,}$")
PRESETS = ("conservative", "explorative")
USER_RE = re.compile(r"^[A-Za-z0-9_-]{3,30}$")
TRANSFER_SELECTOR = "a9059cbb"


def out(obj, code=0):
    print(json.dumps(obj, indent=2))
    sys.exit(code)


def fail(error, **extra):
    out({"error": error, **extra}, 1)


# ---------- keccak-256, only to give the address its EIP-55 casing ----------
_RC = [0x0000000000000001, 0x0000000000008082, 0x800000000000808A, 0x8000000080008000,
       0x000000000000808B, 0x0000000080000001, 0x8000000080008081, 0x8000000000008009,
       0x000000000000008A, 0x0000000000000088, 0x0000000080008009, 0x000000008000000A,
       0x000000008000808B, 0x800000000000008B, 0x8000000000008089, 0x8000000000008003,
       0x8000000000008002, 0x8000000000000080, 0x000000000000800A, 0x800000008000000A,
       0x8000000080008081, 0x8000000000008080, 0x0000000080000001, 0x8000000080008008]
_ROT = [[0, 36, 3, 41, 18], [1, 44, 10, 45, 2], [62, 6, 43, 15, 61], [28, 55, 25, 21, 56], [27, 20, 39, 8, 14]]
_M = (1 << 64) - 1


def _rol(x, n):
    return ((x << n) | (x >> (64 - n))) & _M if n else x


def _f(a):
    for rc in _RC:
        c = [a[x][0] ^ a[x][1] ^ a[x][2] ^ a[x][3] ^ a[x][4] for x in range(5)]
        d = [c[(x - 1) % 5] ^ _rol(c[(x + 1) % 5], 1) for x in range(5)]
        a = [[a[x][y] ^ d[x] for y in range(5)] for x in range(5)]
        b = [[0] * 5 for _ in range(5)]
        for x in range(5):
            for y in range(5):
                b[y][(2 * x + 3 * y) % 5] = _rol(a[x][y], _ROT[x][y])
        a = [[b[x][y] ^ ((~b[(x + 1) % 5][y]) & b[(x + 2) % 5][y]) for y in range(5)] for x in range(5)]
        a[0][0] ^= rc
    return a


def keccak256(data):
    rate = 136
    data = bytearray(data)
    data.append(0x01)
    while len(data) % rate:
        data.append(0)
    data[-1] |= 0x80
    a = [[0] * 5 for _ in range(5)]
    for off in range(0, len(data), rate):
        blk = data[off:off + rate]
        for i in range(rate // 8):
            a[i % 5][i // 5] ^= int.from_bytes(blk[8 * i:8 * i + 8], "little")
        a = _f(a)
    res = b""
    for i in range(4):
        res += a[i % 5][i // 5].to_bytes(8, "little")
    return res


def checksum(addr):
    low = addr[2:].lower()
    h = keccak256(low.encode()).hex()
    return "0x" + "".join(c.upper() if int(h[i], 16) >= 8 else c for i, c in enumerate(low))


def owner_arg(value):
    if not ADDR_RE.match(value or ""):
        fail("bad_owner", hint="--owner is the owner's agentWalletAddress from `bevo-read me`")
    return checksum(value)


# ---------- state ----------
def home():
    h = os.environ.get("YIELDSEEKER_HOME") or os.path.join(os.path.expanduser("~"), ".yieldseeker")
    os.makedirs(os.path.join(h, "out"), mode=0o700, exist_ok=True)
    try:
        os.chmod(h, 0o700)
    except OSError:
        pass
    return h


def write_private(path, text):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(text)


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def session_path(owner):
    return os.path.join(home(), f"session-{owner.lower()}.json")


def pending_path(owner):
    return os.path.join(home(), f"pending-{owner.lower()}.json")


def now():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + f"{dt.microsecond // 1000:03d}Z"


def parse_iso(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def load_session(owner, need_user=True):
    s = read_json(session_path(owner))
    if not s or not s.get("token"):
        fail("not_signed_in", next="sign-in")
    if parse_iso(s["expiresAt"]) <= now() + timedelta(minutes=5):
        fail("session_expired", next="sign-in")
    if need_user and not s.get("userId"):
        fail("no_account", next="sign-up")
    return s


# ---------- http ----------
def http(method, path, token=None, body=None):
    headers = {"Accept": "application/json", "User-Agent": "yieldseeker-butler-skill/1.0"}
    data = None
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    if token:
        headers["Authorization"] = "Signature " + token
    req = urllib.request.Request(BASE + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            text = resp.read().decode("utf-8", "replace")
            return resp.status, (json.loads(text) if text.strip() else {})
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", "replace")
        if e.code == 429:
            fail("rate_limited", retryAfterSeconds=e.headers.get("Retry-After"),
                 hint="wait that long; do not retry in a loop")
        try:
            payload = json.loads(text)
        except ValueError:
            payload = text[:500]
        return e.code, {"_http_error": e.code, "body": payload}
    except urllib.error.URLError as e:
        fail("network", reason=str(e.reason))


def must(method, path, token=None, body=None):
    code, js = http(method, path, token, body)
    if isinstance(js, dict) and "_http_error" in js:
        fail("api_error", http=code, path=path.split("?")[0], body=js["body"])
    return js


# ---------- helpers ----------
def to_raw(amount, decimals):
    try:
        d = Decimal(str(amount))
    except InvalidOperation:
        fail("bad_amount")
    if d <= 0:
        fail("bad_amount", hint="must be more than zero")
    scaled = d * (Decimal(10) ** decimals)
    if scaled != scaled.to_integral_value():
        fail("bad_amount", hint=f"more than {decimals} decimal places")
    return int(scaled)


def agent_ref(s, agent_id):
    if not ID_RE.match(agent_id or ""):
        fail("bad_agent")
    return f"/v1/users/{s['userId']}/agents/{agent_id}"


def need_yes(a, what):
    if not a.yes:
        fail("needs_confirmation", action=what,
             hint="tell the owner exactly this, wait for a clear yes, then run it again with --yes")


def find_agent(s, agent_id):
    js = must("GET", f"/v1/users/{s['userId']}/agents", s["token"])
    for ag in js.get("agents", []):
        if ag.get("agentId") == agent_id:
            return ag
    fail("agent_not_found")


def asset_info(address):
    js = must("GET", f"/v1/chains/{CHAIN}/assets/address/{address}")
    return js.get("asset", {})


def agent_wallet(s, agent_id):
    js = must("GET", agent_ref(s, agent_id) + "/wallet", s["token"])
    w = (js.get("agentWallet") or {}).get("walletAddress")
    if not w or not ADDR_RE.match(w):
        fail("no_agent_wallet")
    return w


# ---------- commands ----------
def cmd_markets(a):
    js = must("GET", f"/v1/chains/{CHAIN}/supported-assets")
    out({"chainId": CHAIN, "supportedAssets": js,
         "note": "Observed rate ranges are what agents achieved, never a promise or a forecast."})


def cmd_session(a):
    owner = owner_arg(a.owner)
    s = read_json(session_path(owner))
    if not s or not s.get("token"):
        out({"signedIn": False, "next": "sign-in"})
    left = (parse_iso(s["expiresAt"]) - now()).total_seconds() / 86400
    if left <= 0.003:
        out({"signedIn": False, "reason": "expired", "next": "sign-in"})
    out({"signedIn": True, "hasAccount": bool(s.get("userId")), "daysLeft": round(left, 1),
         "renewSoon": left < 2, "next": None if s.get("userId") else "sign-up"})


def cmd_siwe(a):
    owner = owner_arg(a.owner)
    issued = now()
    expires = issued + timedelta(days=TOKEN_DAYS)
    nonce = "".join(secrets.choice("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789") for _ in range(16))
    message = "\n".join([
        f"{SIWE_DOMAIN} wants you to sign in with your Ethereum account:",
        owner,
        "",
        SIWE_STATEMENT,
        "",
        f"URI: {SIWE_URI}",
        "Version: 1",
        f"Chain ID: {CHAIN}",
        f"Nonce: {nonce}",
        f"Issued At: {iso(issued)}",
        f"Expiration Time: {iso(expires)}",
    ])
    reading = (f"Sign in to YieldSeeker as {owner[:6]}...{owner[-4:]} on Base, valid until "
               f"{expires.strftime('%d %b %Y')} (UTC). Butler can then read your YieldSeeker account, "
               "create and deploy an agent, and ask the agent to move money between its vaults and its own wallet. "
               "It cannot send money out of the agent wallet: that always needs a separate transaction you approve. "
               "Signing sends no funds and costs no gas.")
    base = os.path.join(home(), "out")
    mfile = os.path.join(base, f"siwe-{nonce}-message.txt")
    rfile = os.path.join(base, f"siwe-{nonce}-reading.txt")
    write_private(mfile, message)
    write_private(rfile, reading)
    write_private(pending_path(owner), json.dumps({"message": message, "expiresAt": iso(expires), "nonce": nonce}))
    out({"messageFile": mfile, "readingFile": rfile, "chainId": CHAIN,
         "purpose": f"Sign in to YieldSeeker for {TOKEN_DAYS} days (cannot send funds out)",
         "expiresAt": iso(expires)})


def cmd_login(a):
    owner = owner_arg(a.owner)
    if not SIG_RE.match(a.signature or ""):
        fail("bad_signature", hint="expected the 0x signature from the approved card")
    pend = read_json(pending_path(owner))
    if not pend:
        fail("no_pending_message", next="sign-in")
    token = base64.b64encode(json.dumps({"message": pend["message"], "signature": a.signature},
                                        separators=(",", ":")).encode("utf-8")).decode("ascii")
    code, js = http("POST", "/v1/users/login-with-wallet", token, {"walletAddress": owner})
    session = {"token": token, "owner": owner, "expiresAt": pend["expiresAt"], "userId": None}
    if code == 200 and isinstance(js, dict) and (js.get("user") or {}).get("userId"):
        session["userId"] = js["user"]["userId"]
        write_private(session_path(owner), json.dumps(session))
        os.remove(pending_path(owner))
        out({"status": "signed_in", "username": js["user"].get("username"), "expiresAt": pend["expiresAt"]})
    body = js.get("body") if isinstance(js, dict) else None
    if "NO_USER" in json.dumps(body) or (code == 200 and not (js.get("user") if isinstance(js, dict) else None)):
        write_private(session_path(owner), json.dumps(session))
        os.remove(pending_path(owner))
        out({"status": "no_account", "next": "sign-up"})
    fail("login_refused", http=code, body=body,
         hint="the signature was not accepted; do not retry with a new key. See references/signin.md")


def cmd_signup(a):
    owner = owner_arg(a.owner)
    s = load_session(owner, need_user=False)
    if s.get("userId"):
        out({"status": "already_has_account"})
    if not USER_RE.match(a.username or ""):
        fail("bad_username", hint="3 to 30 letters, digits, '_' or '-'")
    need_yes(a, f"create a YieldSeeker account named {a.username} for the owner's Butler wallet")
    js = must("POST", "/v1/users", None,
              {"walletAddress": owner, "username": a.username, "signatureString": s["token"]})
    uid = (js.get("user") or {}).get("userId")
    if not uid:
        fail("signup_no_user")
    s["userId"] = uid
    write_private(session_path(owner), json.dumps(s))
    out({"status": "account_created", "username": js["user"].get("username")})


def human(raw, decimals):
    """Smallest units to a plain decimal string, or None if the value is not an integer string."""
    if isinstance(raw, str) and re.fullmatch(r"-?[0-9]+", raw) and isinstance(decimals, int):
        d = Decimal(raw) / (Decimal(10) ** decimals)
        return format(d.normalize(), "f") if d else "0"
    return None


def cmd_status(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    agents = must("GET", f"/v1/users/{s['userId']}/agents", s["token"]).get("agents", [])
    symbols = {}
    rows, details = [], []
    for ag in agents:
        if a.agent and ag.get("agentId") != a.agent:
            continue
        ref = agent_ref(s, ag["agentId"])
        raw = {"agent": ag}
        for key, path in (("wallet", "/wallet"), ("snapshot", "/snapshot"), ("positions", "/vault-positions")):
            code, js = http("GET", ref + path, s["token"])
            raw[key] = js if code == 200 else {"unavailable": code}
        addr = str(ag.get("assetAddress", "")).lower()
        if addr not in symbols:
            code, js = http("GET", f"/v1/chains/{CHAIN}/assets/address/{addr}")
            symbols[addr] = (js.get("asset") or {}).get("symbol") if code == 200 and isinstance(js, dict) else None
        wallet = (raw["wallet"].get("agentWallet") or {}) if isinstance(raw["wallet"], dict) else {}
        snap = (raw["snapshot"].get("agentSnapshot") or {}) if isinstance(raw["snapshot"], dict) else {}
        if "unavailable" in raw["wallet"]:
            deployed = None
        else:
            deployed = bool(wallet.get("initializedDate"))
        dec = snap.get("baseAssetDecimals")
        positions = []
        for p in (raw["positions"].get("vaultPositions") or []) if isinstance(raw["positions"], dict) else []:
            vo = p.get("vaultOption") or {}
            positions.append({"vault": vo.get("address"), "name": vo.get("name"), "provider": vo.get("provider"),
                              "assetsBase": p.get("assetsBase"), "withdrawableAssetsBase": p.get("withdrawableAssetsBase"),
                              "netApy": p.get("netApy")})
        rows.append({
            "agentId": ag.get("agentId"), "name": ag.get("name"), "emoji": ag.get("emoji"),
            "type": ag.get("type"), "baseAsset": symbols[addr], "preset": ag.get("rulePreset"),
            "deployed": deployed, "agentWallet": wallet.get("walletAddress"),
            "totalValue": human(snap.get("totalValueBase"), dec) if snap else None,
            "totalValueBase": snap.get("totalValueBase"), "baseAssetDecimals": dec,
            "netDeposits": human(snap.get("netDepositsBase"), dec) if snap else None,
            "snapshotUpdated": snap.get("updatedDate"), "positions": positions,
        })
        details.append(raw)
    names = "; ".join(
        f"{r['name']} ({r['baseAsset'] or 'unknown asset'}, {r['preset'] or 'default'} preset, "
        f"{'deployed' if r['deployed'] else ('not deployed' if r['deployed'] is False else 'deploy state unknown')}, "
        f"{r['totalValue'] if r['totalValue'] is not None else 'no balance yet'} {r['baseAsset'] or ''})".replace(" )", ")")
        for r in rows)
    res = {"count": len(rows), "summary": f"{len(rows)} agent{'s' if len(rows) != 1 else ''}" + (f": {names}" if rows else ""),
           "agents": rows,
           "note": "totalValue is the snapshot's total in the base asset, assuming its smallest units; "
                   "netApy is a recent figure, not a promise."}
    if a.raw:
        res["details"] = details
    out(res)


READS = {"wallet": "/wallet", "snapshot": "/snapshot", "vault-positions": "/vault-positions",
         "balance-sheet": "/balance-sheet", "actions": "/actions", "insights": "/insights",
         "historic-position": "/historic-position", "rule-boundaries": "/rule-boundaries"}


def cmd_read(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    if a.what not in READS:
        fail("bad_read", allowed=sorted(READS))
    path = agent_ref(s, a.agent) + READS[a.what]
    if a.what == "snapshot" and a.fresh:
        path += "?shouldForceRefresh=true"
    if a.what == "actions":
        path += f"?limit={max(1, min(int(a.limit), 50))}"
    out(must("GET", path, s["token"]))


def resolve_asset(want):
    """A supported Base asset by symbol or address, read from the public list. No address is baked in."""
    js = must("GET", f"/v1/chains/{CHAIN}/supported-assets")
    items = [x.get("asset") or {} for x in js.get("supportedAssets", [])]
    w = (want or "USDC").strip().lower()
    for it in items:
        if str(it.get("symbol", "")).lower() == w or str(it.get("address", "")).lower() == w:
            return it
    fail("unsupported_asset", asked=want, allowed=[i.get("symbol") for i in items],
         hint="--asset is a symbol from `markets`, or one of their addresses")


def check_name_emoji(name, emoji, required):
    if name is not None and not (1 <= len(name.strip()) <= 40):
        fail("bad_name", hint="1 to 40 characters; YieldSeeker documents no other rule, so it may refuse some")
    if emoji is not None and not (1 <= len(emoji) <= 8):
        fail("bad_emoji", hint="one emoji")
    if required and (name is None or emoji is None):
        fail("bad_name_or_emoji")


def cmd_create_agent(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    if a.preset not in PRESETS:
        fail("bad_preset", allowed=list(PRESETS))
    check_name_emoji(a.name, a.emoji, True)
    asset = resolve_asset(a.asset)
    for ag in must("GET", f"/v1/users/{s['userId']}/agents", s["token"]).get("agents", []):
        if str(ag.get("name", "")).strip().lower() == a.name.strip().lower() \
                and str(ag.get("assetAddress", "")).lower() == str(asset.get("address", "")).lower():
            out({"status": "already_exists", "agent": ag, "note": "nothing was created"})
    need_yes(a, f"create a {asset.get('symbol')} Vault Agent named {a.name.strip()} with the {a.preset} rule preset "
                "(no funds move and nothing is deposited)")
    js = must("POST", f"/v1/users/{s['userId']}/agents", s["token"],
              {"name": a.name.strip(), "emoji": a.emoji, "rulePreset": a.preset, "chainId": CHAIN,
               "assetAddress": asset["address"], "type": "vault"})
    out({"status": "created", "baseAsset": asset.get("symbol"), "agent": js.get("agent")})


def cmd_update_agent(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    if a.name is None and a.emoji is None and a.preset is None:
        fail("nothing_to_change", hint="give at least one of --name, --emoji, --preset")
    if a.preset is not None and a.preset not in PRESETS:
        fail("bad_preset", allowed=list(PRESETS))
    check_name_emoji(a.name, a.emoji, False)
    cur = find_agent(s, a.agent)
    body, parts = {}, []
    if a.name is not None and a.name.strip() != cur.get("name"):
        body["name"] = a.name.strip()
        parts.append(f"rename it from {cur.get('name')} to {body['name']}")
    if a.emoji is not None and a.emoji != cur.get("emoji"):
        body["emoji"] = a.emoji
        parts.append(f"change its emoji to {a.emoji}")
    if a.preset is not None and a.preset != cur.get("rulePreset"):
        body["rulePreset"] = a.preset
        parts.append(f"switch its rule preset from {cur.get('rulePreset') or 'default'} to {a.preset} "
                     "(the agent may then rebalance its vaults)")
    if not body:
        out({"status": "unchanged", "agent": cur, "note": "it already matches; nothing was sent"})
    need_yes(a, f"for agent {cur.get('name')}: " + "; ".join(parts) + " (no funds move)")
    js = must("PATCH", agent_ref(s, a.agent), s["token"], body)
    ag = js.get("agent") or {}
    want = {"name": body.get("name"), "emoji": body.get("emoji"), "rulePreset": body.get("rulePreset")}
    off = [k for k, v in want.items() if v is not None and ag.get(k) != v]
    out({"status": "updated" if not off else "updated_but_differs", "changed": sorted(body), "agent": ag,
         **({"differs": off, "hint": "read `status` before telling the owner it is done"} if off else {})})


def cmd_deposit_plan(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    ag = find_agent(s, a.agent)
    if ag.get("chainId") != CHAIN:
        fail("wrong_chain", hint="this skill handles Base agents only")
    asset_addr = ag.get("assetAddress")
    asset = asset_info(asset_addr)
    raw = to_raw(a.amount, int(asset.get("decimals", 0)))
    wallet = agent_wallet(s, a.agent)
    need_yes(a, f"prepare an unsigned transfer of {a.amount} {asset.get('symbol')} into agent {ag.get('name')}")
    tx = must("POST", agent_ref(s, a.agent) + "/prepare-deposit", s["token"], {"amountRaw": str(raw)}).get("transaction", {})
    data = (tx.get("data") or "").lower()
    problems = []
    if str(tx.get("chainId")) != str(CHAIN):
        problems.append("chain is not Base")
    if str(tx.get("from", "")).lower() != owner.lower():
        problems.append("sender is not the owner's wallet")
    if str(tx.get("to", "")).lower() != str(asset_addr).lower():
        problems.append("destination is not the agent's base asset contract")
    if str(tx.get("value", "0")) not in ("0", "0x0", ""):
        problems.append("it carries native value")
    body = data[2:] if data.startswith("0x") else data
    if not body.startswith(TRANSFER_SELECTOR) or len(body) != 8 + 128:
        problems.append("calldata is not a plain token transfer")
    else:
        if int(body[8:72], 16) != int(wallet, 16):
            problems.append("recipient is not the agent's wallet")
        if int(body[72:136], 16) != raw:
            problems.append("amount differs from the one confirmed")
    if problems:
        fail("tx_mismatch", problems=problems, hint="send nothing; tell the owner and offer to try again later")
    out({"txs": [{"to": tx["to"], "data": tx["data"], "chain_id": CHAIN}], "op": "deposit",
         "amount": a.amount, "symbol": asset.get("symbol"), "agentWallet": wallet,
         "summary": f"Transfer {a.amount} {asset.get('symbol')} from the owner's wallet to the agent's wallet on Base"})


def cmd_withdraw_plan(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    ag = find_agent(s, a.agent)
    if ag.get("chainId") != CHAIN:
        fail("wrong_chain", hint="this skill handles Base agents only")
    asset = asset_info(ag.get("assetAddress"))
    body = {}
    label = "everything idle in the agent wallet"
    if a.amount and a.amount != "all":
        body["amountRaw"] = str(to_raw(a.amount, int(asset.get("decimals", 0))))
        label = f"{a.amount} {asset.get('symbol')}"
    wallet = agent_wallet(s, a.agent)
    need_yes(a, f"prepare an unsigned withdrawal of {label} from agent {ag.get('name')} to the owner's wallet")
    tx = must("POST", agent_ref(s, a.agent) + "/prepare-withdrawal", s["token"], body).get("transaction", {})
    problems = []
    if str(tx.get("chainId")) != str(CHAIN):
        problems.append("chain is not Base")
    if str(tx.get("from", "")).lower() != owner.lower():
        problems.append("sender is not the owner's wallet")
    if str(tx.get("to", "")).lower() != wallet.lower():
        problems.append("destination is not the agent's own wallet")
    if str(tx.get("value", "0")) not in ("0", "0x0", ""):
        problems.append("it carries native value")
    if not re.match(r"^0x[0-9a-fA-F]{8,}$", tx.get("data") or ""):
        problems.append("calldata is empty")
    if problems:
        fail("tx_mismatch", problems=problems, hint="send nothing; tell the owner")
    out({"txs": [{"to": tx["to"], "data": tx["data"], "chain_id": CHAIN}], "op": "withdraw",
         "agentWallet": wallet, "summary": f"Withdraw {label} from the agent wallet to the owner's wallet on Base",
         "note": "Only idle balance leaves this way; money in a vault must be brought out first (withdraw-from-vault)."})


def cmd_withdraw_from_vault(a):
    owner = owner_arg(a.owner)
    s = load_session(owner)
    ag = find_agent(s, a.agent)
    if str(ag.get("type", "")).lower() != "vault":
        fail("not_a_vault_agent", hint="withdraw-from-position here is for Vault Agents only")
    if not ADDR_RE.match(a.vault or ""):
        fail("bad_vault", hint="--vault is a vault address from `read vault-positions`")
    pos = must("GET", agent_ref(s, a.agent) + "/vault-positions", s["token"]).get("vaultPositions", [])
    match = next((p for p in pos if str((p.get("vaultOption") or {}).get("address", "")).lower() == a.vault.lower()), None)
    if not match:
        fail("vault_not_in_positions")
    asset = asset_info(ag.get("assetAddress"))
    withdrawable = int(match.get("withdrawableAssetsRaw") or 0)
    if a.amount == "all":
        raw = withdrawable
    else:
        raw = to_raw(a.amount, int(asset.get("decimals", 0)))
    if raw <= 0 or raw > withdrawable:
        fail("more_than_withdrawable", withdrawableAssetsBase=match.get("withdrawableAssetsBase"))
    label = "all that is withdrawable" if a.amount == "all" else f"{a.amount} {asset.get('symbol')}"
    need_yes(a, f"bring {label} out of the vault into agent {ag.get('name')}'s own wallet (no funds leave the agent)")
    js = must("POST", agent_ref(s, a.agent) + "/withdraw-from-position", s["token"],
              {"chainId": CHAIN, "vaultAddress": match["vaultOption"]["address"], "assetsRaw": str(raw)})
    out({"status": "submitted", "transactionHash": js.get("transactionHash"),
         "next": "Read the agent's wallet and positions again; the money is then idle in the agent wallet."})


def cmd_simple_post(path_suffix, what):
    def run(a):
        owner = owner_arg(a.owner)
        s = load_session(owner)
        need_yes(a, what.format(agent=a.agent))
        out({"status": "ok", "response": must("POST", agent_ref(s, a.agent) + path_suffix, s["token"], {})})
    return run


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add(cmd, fn, /, owner=True, agent=False, yes=False, **extra):
        p = sub.add_parser(cmd)
        if owner:
            p.add_argument("--owner", required=True)
        if agent:
            p.add_argument("--agent", required=True)
        if yes:
            p.add_argument("--yes", action="store_true")
        for flag, kw in extra.items():
            p.add_argument("--" + flag.replace("_", "-"), **kw)
        p.set_defaults(fn=fn)
        return p

    add("markets", cmd_markets, owner=False)
    add("session", cmd_session)
    add("siwe", cmd_siwe)
    add("login", cmd_login, signature={"required": True})
    add("signup", cmd_signup, yes=True, username={"required": True})
    p = add("status", cmd_status)
    p.add_argument("--agent")
    p.add_argument("--raw", action="store_true")
    p = add("read", cmd_read, agent=True, what={"required": True}, limit={"default": 10})
    p.add_argument("--fresh", action="store_true")
    add("create-agent", cmd_create_agent, yes=True, name={"required": True}, emoji={"required": True},
        preset={"required": True}, asset={"default": "USDC"})
    add("update-agent", cmd_update_agent, agent=True, yes=True, name={}, emoji={}, preset={})
    add("deposit-plan", cmd_deposit_plan, agent=True, yes=True, amount={"required": True})
    add("withdraw-plan", cmd_withdraw_plan, agent=True, yes=True, amount={"default": "all"})
    add("withdraw-from-vault", cmd_withdraw_from_vault, agent=True, yes=True,
        vault={"required": True}, amount={"required": True})
    add("deploy", cmd_simple_post("/deploy", "deploy agent {agent} on-chain (needs its base-asset minimum already in its wallet)"),
        agent=True, yes=True)
    add("deposit-made", cmd_simple_post("/deposit-made", "tell YieldSeeker agent {agent} that a deposit has confirmed so it allocates it now"),
        agent=True, yes=True)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
