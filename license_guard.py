# ═══════════════════════════════════════════════════════════════
# license_guard.py — LALA DIGITAL key check v2 (stdlib only, no pip)
# ═══════════════════════════════════════════════════════════════
import os
import re
import sys
import hmac
import json
import time
import uuid
import asyncio
import hashlib
import secrets
import subprocess
import webbrowser
import urllib.request
import urllib.error

# ── শুধু এই ৩টা বদলাতে পারেন ──────────────────────────────────
API_URL     = "https://my-worker.mdchalchal118.workers.dev"  # Cloudflare Worker URL
KEY_PAGE    = "https://tcpbotkey.netlify.app"                         # আপনার কি-জেনারেটর ওয়েবসাইট
CLIENT_SALT = "lala-client-salt-change-me"                         # worker-এর CLIENT_SALT এর সাথে হুবহু মিল থাকতে হবে
# ──────────────────────────────────────────────────────────────

HOME        = os.path.expanduser("~")
DEVICE_FILE = os.path.join(HOME, ".lala_device")
KEY_FILE    = os.path.join(HOME, ".lala_key")
RECHECK_EVERY = 300  # প্রতি ৫ মিনিটে সার্ভারে চেক
KEY_RE = re.compile(r"^[A-Z2-9]{4}(-[A-Z2-9]{4}){3}$")  # যেমন: NX9K-7R2M-P4W8-L6T3

C = "\033[1;36m"; G = "\033[1;32m"; Y = "\033[1;33m"; R = "\033[1;31m"; P = "\033[1;35m"; X = "\033[0m"

MESSAGES = {
    "invalid_key":   "Key vul. Abar dekhe likhun (jemon: NX9K-7R2M-P4W8-L6T3).",
    "used_by_other": "Ei key onno device-e byabohar hoye geche. Ekta key shudhu ekta device-e chole.",
    "expired":       "Ei key-er shomoy shesh. Website theke notun key nin.",
    "bad_json":      "Request thik nai.",
}


def device_id():
    try:
        with open(DEVICE_FILE, "r") as f:
            raw = f.read().strip()
    except OSError:
        raw = ""
    if not raw:
        raw = uuid.uuid4().hex
        try:
            with open(DEVICE_FILE, "w") as f:
                f.write(raw)
        except OSError:
            pass
    return hashlib.sha256(raw.encode()).hexdigest()[:32]


def _post(path, data, timeout=15):
    """dict ফেরত দেয়; ইন্টারনেট না থাকলে None।"""
    req = urllib.request.Request(
        API_URL + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "lala-bot/2.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"ok": False, "error": f"http_{e.code}"}
    except Exception:
        return None


def verify(key, dev):
    """সার্ভারে কি চেক করে। সার্ভারের সিগনেচারও মিলিয়ে দেখে (নকল সার্ভার ঠেকাতে)।"""
    nonce = secrets.token_hex(12)
    res = _post("/verify", {"key": key, "device": dev, "nonce": nonce})
    if res is not None and res.get("ok"):
        want = hmac.new(CLIENT_SALT.encode(), f"{nonce}|{int(res['remaining'])}".encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(want, str(res.get("sig", ""))):
            return {"ok": False, "error": "bad_sig"}
    return res


def open_key_page():
    print(f"\n{C}Key generator website:{X} {KEY_PAGE}")
    opened = False
    for cmd in (["termux-open-url", KEY_PAGE],
                ["am", "start", "-a", "android.intent.action.VIEW", "-d", KEY_PAGE]):
        try:
            if subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode == 0:
                opened = True
                break
        except Exception:
            continue
    if not opened:
        try:
            opened = webbrowser.open(KEY_PAGE)
        except Exception:
            opened = False
    if not opened:
        print(f"{Y}Browser nije khullo na. Upore-r link copy kore browser-e kholun.{X}")


def _fmt(sec):
    h, rem = divmod(int(sec), 3600)
    m, s = divmod(rem, 60)
    return f"{h} ghonta {m:02d} minute {s:02d} second"


def _save_key(key):
    try:
        with open(KEY_FILE, "w") as f:
            f.write(key)
        os.chmod(KEY_FILE, 0o600)
    except OSError:
        pass


def _saved_key():
    try:
        with open(KEY_FILE, "r") as f:
            k = f.read().strip().upper()
        return k if KEY_RE.match(k) else ""
    except OSError:
        return ""


def require_license():
    """সঠিক কি না দেওয়া পর্যন্ত থামিয়ে রাখে। ফেরত দেয়: (বাকি_সেকেন্ড, কি)"""
    print(f"\n{P}{'═' * 56}{X}")
    print(f"{Y}{'LALA DIGITAL — KEY DORKAR'.center(56)}{X}")
    print(f"{P}{'═' * 56}{X}\n")

    dev = device_id()

    # ১) আগের সেভ করা কি এখনও চালু থাকলে নিজে থেকেই ঢুকে যাবে
    env_key = os.environ.get("LALA_KEY", "").strip().upper() or _saved_key()
    if env_key:
        res = verify(env_key, dev)
        if res and res.get("ok"):
            rem = int(res["remaining"])
            print(f"{G}✔ Ager key chalu ache. Baki shomoy: {_fmt(rem)}{X}\n")
            return rem, env_key
        env_key = ""

    # ২) নতুন কি
    while True:
        ans = input(f"{C}Apnar kache key ache? (Thakle Y, na thakle N likhun): {X}").strip().lower()
        if ans in ("y", "yes"):
            break
        if ans in ("n", "no"):
            open_key_page()
            print(f"{Y}Website theke key nin, tarpor ekhane paste korun.{X}")
            break

    for _ in range(6):
        key = input(f"{C}Apnar key ekhane paste korun: {X}").strip().upper()
        if not KEY_RE.match(key):
            print(f"{R}✘ {MESSAGES['invalid_key']}{X}")
            continue
        res = verify(key, dev)
        if res is None:
            print(f"{R}✘ Key server-e jaoa jachhe na. Internet dekhun.{X}")
        elif res.get("ok"):
            rem = int(res["remaining"])
            _save_key(key)
            print(f"{G}✔ Key thik ache! Baki shomoy: {_fmt(rem)}{X}\n")
            return rem, key
        elif res.get("error") == "bad_sig":
            print(f"{R}✘ Server-er uttor milchhe na (CLIENT_SALT dui jayegay ek rakhun).{X}")
        else:
            print(f"{R}✘ {MESSAGES.get(res.get('error'), 'Key jachai hoyni.')}{X}")
            if res.get("error") == "expired":
                open_key_page()
    sys.exit(1)


async def watchdog(remaining, key):
    """কি-এর সময় শেষ (বা সার্ভার কি বাতিল করলে) ফিরে আসে — তখন বট বন্ধ হবে।"""
    dev = device_id()
    loop = asyncio.get_running_loop()
    deadline = time.monotonic() + remaining
    last_notice = time.monotonic()

    while True:
        left = deadline - time.monotonic()
        if left <= 0:
            return
        await asyncio.sleep(min(RECHECK_EVERY, left))

        res = await loop.run_in_executor(None, verify, key, dev)
        if res is not None:
            if not res.get("ok"):
                return
            deadline = time.monotonic() + int(res["remaining"])  # সার্ভারের সময়ের সাথে মিলিয়ে নেয়

        if time.monotonic() - last_notice >= 1800:
            last_notice = time.monotonic()
            print(f"{C}ℹ Key-er baki shomoy: {_fmt(max(0, deadline - time.monotonic()))}{X}")


def show_expired():
    print(f"\n{P}{'═' * 56}{X}")
    print(f"{R}{'APNAR KEY-ER SHOMOY SHESH'.center(56)}{X}")
    print(f"{P}{'═' * 56}{X}")
    print(f"{Y}Bot bondho hoyeche. Notun key nin ekhan theke:{X}")
    print(f"{C}{KEY_PAGE}{X}\n")
