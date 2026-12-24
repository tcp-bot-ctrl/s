import json, os, shutil, subprocess, threading, time, uuid, webbrowser
import urllib.request, urllib.error

API = "https://muddy-darkness-114f.porigaming50.workers.dev/verify"   # আপনার Cloudflare Worker লিংক + /verify
SITE = "https://keynovabd.netlify.app"                   # আপনার কি ওয়েবসাইটের লিংক
ID_FILE = os.path.join(os.path.expanduser("~"), ".aquakey_device")

def device_id():
    if not os.path.exists(ID_FILE):
        with open(ID_FILE, "w") as f:
            f.write(str(uuid.uuid4()))
    with open(ID_FILE) as f:
        return f.read().strip()

def check(key):
    body = json.dumps({"key": key, "deviceId": device_id()}).encode()
    req = urllib.request.Request(API, body, {"Content-Type": "application/json", "User-Agent": "AquaKeyBot"})
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.load(r)["remaining"]

def stop(msg):
    print("\n\033[1;31m" + msg + "\033[0m", flush=True)
    os._exit(1)

R, G, Y, C, M, B, X = "\033[1;31m", "\033[1;32m", "\033[1;33m", "\033[1;36m", "\033[1;35m", "\033[1;37m", "\033[0m"
W = 34  # phone er screen e fit hobe

def box(title, lines, color=C):
    print(f"\n{color}╔{'═' * W}╗{X}")
    print(f"{color}║{Y}{title.center(W)}{color}║{X}")
    print(f"{color}╠{'═' * W}╣{X}")
    for text, c in lines:
        print(f"{color}║{c} {text:<{W - 1}}{color}║{X}")
    print(f"{color}╚{'═' * W}╝{X}")

def open_site():
    url = SITE.rstrip("/") + "/?device=" + device_id()
    box("KEY NEWAR NIYOM", [
        ("Step 1: Website e jan", B),
        ("Step 2: Time button chapun", B),
        ("Step 3: Ad ta sesh korun", B),
        ("Step 4: Key ta copy korun", B),
        ("Step 5: Termux e ese paste din", B),
    ], M)
    def launch():
        try:
            if shutil.which("termux-open-url"):
                subprocess.run(["termux-open-url", url], check=False)
            else:
                webbrowser.open(url)
        except Exception:
            pass

    # age browser kholar kaj shuru, sathe sathe timer cholbe
    opener = threading.Thread(target=launch, daemon=True)
    opener.start()
    sec = 0
    while sec < 5 or (opener.is_alive() and sec < 20):
        sec += 1
        print(f"\r{Y}Browser khulche... {sec} sec {X}", end="", flush=True)
        time.sleep(1)
    print()
    print(f"{B}Browser na khulle ei link e jan:{X}\n{C}{url}{X}")

def ask_key():
    """Sothik key na paoa porjonto bot chalu hobe na."""
    while True:
        box("KEY VERIFICATION", [
            ("Apnar kache ki KEY ache?", B),
            ("", B),
            ("[Y] Haa, amar key ache", G),
            ("[N] Na, notun key nibo", R),
        ])
        ans = input(f"{Y}Y ba N likhun >> {X}").strip().lower()
        if ans == "n":
            open_site()
        elif ans != "y":
            print(f"{R}Shudhu Y othoba N likhun.{X}")
            continue
        key = input(f"{G}Apnar KEY din >> {X}").strip()
        if not key:
            continue
        try:
            return key, check(key)
        except urllib.error.HTTPError:
            box("KEY BATIL", [
                ("Key vul, meyad sesh, othoba", B),
                ("onno device e cholche.", B),
            ], R)
        except Exception:
            box("CONNECTION NEI", [
                ("Internet ba VPN check kore", B),
                ("abar chesta korun.", B),
            ], R)

def guard():
    """Bot shuru howar age ekbar dakun."""
    key, left = ask_key()
    box("KEY SOTHIK", [
        (f"Baki somoy: {left // 3600}h {left % 3600 // 60}m {left % 60}s", B),
        ("Bot chalu hocche...", B),
    ], G)
    time.sleep(2)
    state = {"end": time.time() + left, "mono": time.monotonic() + left}

    def timer():
        while time.time() < state["end"] and time.monotonic() < state["mono"]:
            time.sleep(0.2)
        stop("Somoy sesh. Bot bondho holo.")

    def heartbeat():
        misses = 0
        while True:
            time.sleep(30)
            try:
                check(key)
                misses = 0
            except urllib.error.HTTPError:
                stop("Key ta ar valid noy. Bot bondho.")
            except Exception:
                misses += 1
                if misses >= 3:
                    stop("Server er sathe connection nei.")

    threading.Thread(target=timer, daemon=True).start()
    threading.Thread(target=heartbeat, daemon=True).start()
