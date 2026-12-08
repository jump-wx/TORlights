"""
TORlights, Tornado Warning Alerts for Monster Smart Lighting
coded by jumpwx

  pip install requests
  python TORlights.py              # run program (asks for your color the first time)
  python TORlights.py --test       # test blink
  python TORlights.py --setcolor   # pick a new resting color
"""

import json
import os
import sys
import threading
import time
import requests

# settings
POLL_SECONDS = 10
BLINKS = 3
QUIET_HOURS = 5          # hours with no tornado warnings before the next one counts as "unexpected"
LONG_BLINK_SECONDS = 5   # how long the attention-grabbing blink lasts
ON_TIME = 0.5
OFF_TIME = 0.4
CONTACT_EMAIL = "torlights@gmail.com"

# default resting rgb color (used if you just press Enter at the color prompt)
# raise the first value toward 255 for brighter
BASE_COLOR_RGB = (200, 0, 255)

# seconds length to re-assert the purple beat
REFRESH_SECONDS = 2

DEVICES = ["chromalink"]


CHROMA_URL = "http://localhost:54235/razer/chromasdk"
NWS_URL = "https://api.weather.gov/alerts/active"


def rgb_to_chroma(r, g, b):
    return r | (g << 8) | (b << 16)   # chroma uses BGR byte order


RED = rgb_to_chroma(255, 0, 0)
BASE = rgb_to_chroma(*BASE_COLOR_RGB)

def config_path():
    folder = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(folder, "TORlights", "config.json")


def parse_rgb(text):
    """this turns '200 0 255' or '200,0,255' into (200, 0, 255), or None if invalid"""
    parts = text.replace(",", " ").split()
    if len(parts) != 3:
        return None
    try:
        vals = [int(p) for p in parts]
    except ValueError:
        return None
    if any(v < 0 or v > 255 for v in vals):
        return None
    return tuple(vals)


def load_saved_color():
    try:
        with open(config_path(), "r") as f:
            c = json.load(f).get("base_color_rgb")
        if (isinstance(c, list) and len(c) == 3
                and all(isinstance(v, int) and 0 <= v <= 255 for v in c)):
            return tuple(c)
    except (OSError, ValueError, AttributeError):
        pass
    return None


def save_color(rgb):
    try:
        path = config_path()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump({"base_color_rgb": list(rgb)}, f)
    except OSError as e:
        print(f"couldn't save your color ({e}), youll be asked again next time")


def prompt_for_color():
    print("First time setup....")
    print("Input your resting color as three RGB values from 0 to 255 (R G B).")
    print("Examples: 200 0 255 = purple, 0 0 255 = blue, 255 0 0 = red")
    print(f"Press Enter to use the default {BASE_COLOR_RGB[0]} {BASE_COLOR_RGB[1]} {BASE_COLOR_RGB[2]}.")
    while True:
        try:
            text = input("Resting color (R G B): ")
        except EOFError:
            return BASE_COLOR_RGB   # no console available, use the default
        if not text.strip():
            return BASE_COLOR_RGB
        rgb = parse_rgb(text)
        if rgb:
            return rgb
        print("ERROR: Invalid input. Enter three RGB values as whole numbers from 0 to 255. ex: 200 0 255")


def setup_color(force_prompt=False):
    """loads saved resting color or asks for one the first time"""
    global BASE
    rgb = None if force_prompt else load_saved_color()
    if rgb is None:
        rgb = prompt_for_color()
        save_color(rgb)
        print(f"Saved resting color {rgb[0]} {rgb[1]} {rgb[2]}.\n")
        print(f"To change the resting color, open PowerShell, navigate to the %APPDATA% folder and run .\TORlights.exe --setcolor.\n")
    BASE = rgb_to_chroma(*rgb)
    return rgb


NWS_HEADERS = {
    "User-Agent": f"TornadoLightAlert/4.0 ({CONTACT_EMAIL})",
    "Accept": "application/geo+json",
}


class Chroma:
    """long-lived session with a refresh loop so control is never released to an off color"""

    def __init__(self):
        self.uri = None
        self.lock = threading.Lock()
        self.running = True

    def open(self):
        body = {
            "title": "TORlights, Tornado Warning Alerts for MSL",
            "description": "Flashes lights red on NWS Tornado Warnings",
            "author": {"name": "jumpwx", "contact": "contact"},
            "device_supported": ["keyboard", "mouse", "headset",
                                 "mousepad", "keypad", "chromalink"],
            "category": "application",
        }
        r = requests.post(CHROMA_URL, json=body, timeout=5)
        r.raise_for_status()
        self.uri = r.json()["uri"]
        self._set(BASE)

    def _set(self, color):
        for d in DEVICES:
            requests.put(f"{self.uri}/{d}",
                         json={"effect": "CHROMA_STATIC", "param": color},
                         timeout=5)

    def blink_red(self):
        with self.lock:
            for _ in range(BLINKS):
                self._set(RED)
                time.sleep(ON_TIME)
                self._set(BASE)      # back to purple not off
                time.sleep(OFF_TIME)

    def blink_for(self, seconds):
        """blink red continuously for the # of secs"""
        with self.lock:
            end = time.time() + seconds
            while time.time() < end:
                self._set(RED)
                time.sleep(ON_TIME)
                self._set(BASE)
                time.sleep(OFF_TIME)

    def heartbeat_loop(self):
        while self.running:
            time.sleep(REFRESH_SECONDS)
            try:
                with self.lock:   # means this never interrupts a red blink
                    requests.put(f"{self.uri}/heartbeat", timeout=5)
                    self._set(BASE)   # returns to purple every cycle
            except requests.RequestException:
                # if session lost will try to reopen
                try:
                    with self.lock:
                        self.open()
                except requests.RequestException:
                    pass

    def close(self):
        self.running = False
        try:
            requests.delete(self.uri, timeout=5)
        except requests.RequestException:
            pass


def fetch_tornado_warnings():
    r = requests.get(NWS_URL,
                     params={"event": "Tornado Warning", "status": "actual"},
                     headers=NWS_HEADERS, timeout=15)
    r.raise_for_status()
    return r.json().get("features", [])


def main():
    setup_color("--setcolor" in sys.argv)
    chroma = Chroma()
    chroma.open()
    time.sleep(1.5)
    chroma._set(BASE)   # second push after the white default has landed
    threading.Thread(target=chroma.heartbeat_loop, daemon=True).start()

    try:
        if "--test" in sys.argv:
            print("testing blink")
            chroma.blink_red()
            time.sleep(3)   # watch it settle on purple
            print("finished")
            return

        seen = set()
        first_run = True
        # last time any tornado warning was active, this is used for the 5-hour quiet check
        last_activity = time.time()
        # the first alert after startup always gets the long blink bcuz the
        # script cant know what happened before it launched
        first_blink_pending = True
        print(f"TORlights for MSL v1.0 Copyright (C) jumpwx 2026. All rights reserved.")
        print(f"Scanning for Tornado Warnings every {POLL_SECONDS}s. Press Ctrl+C to stop.")

        while True:
            try:
                new_alerts = []
                features = fetch_tornado_warnings()
                for f in features:
                    props = f["properties"]
                    if props["id"] in seen:
                        continue
                    seen.add(props["id"])
                    if props.get("messageType") == "Alert":
                        new_alerts.append(props)

                now = time.time()
                quiet_for = now - last_activity
                if features:
                    last_activity = now

                if first_run:
                    print(f"STARTUP: {len(seen)} warning(s) currently active.")
                    first_run = False
                elif new_alerts:
                    for p in new_alerts:
                        print(f"TORNADO WARNING: {p.get('areaDesc')}")
                    if first_blink_pending:
                        print("First alert since startup - long blink")
                        first_blink_pending = False
                        chroma.blink_for(LONG_BLINK_SECONDS)
                    elif quiet_for >= QUIET_HOURS * 3600:
                        print(f"New warning after {quiet_for / 3600:.1f}h of quiet")
                        chroma.blink_for(LONG_BLINK_SECONDS)
                    else:
                        chroma.blink_red()

            except requests.RequestException as e:
                print(f"network/API error (will retry): {e}")

            time.sleep(POLL_SECONDS)

    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        chroma.close()


if __name__ == "__main__":
    main()
