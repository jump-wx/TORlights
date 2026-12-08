TORLIGHTS

Tornado Warning alerts for Monster Smart Lighting

TORlights scans the National Weather Service for new Tornado Warnings anywhere in the United States and flashes your Chroma-connected light device red when one is issued. When alerts are not actively issued, your lights stay on a resting color of your choice.

> NOTE: TORlights is a hobby program for radar tracking. This is NOT a substitute for a NOAA Weather Radio or Wireless Emergency Alerts.

FEATURES:

- Checks the NWS alerts API every 10 seconds for new Tornado Warnings nationwide

- Flashes red 3 times for each new issued warning

- Flashes for 5 seconds if a warning comes after 5+ hours with no tornado warnings, so unexpected warning issuances can alert your full attention

- (The first alert after you start the program is always the long blink)

- Choose your own resting color on first launch, it is always remembered after

- Maintains control of the strip so the lights don't flash white or strobe between blinks

REQUIREMENTS:

- Windows PC

- Razer Synapse with Chroma Connect enabled

- If using Monster Smart Lighting, the strip must be turned on and in Chroma Connect mode

QUICK START (EXE):

1. Make sure Razer Synapse is running and Monster Smart Lighting is enabled under Chroma Connect.

2. On first launch, enter your resting color as three RGB values, for example `200 0 255` for purple. Press Enter to use the default.

Keep in mind that Windows SmartScreen or your antivirus may warn about the EXE. This is a common occurence for unsigned programs built with PyInstaller.

OPTIONS:

 `python TORlights.py` --- Runs the program (asks for your color the first time) 
 `python TORlights.py --test` --- Test blink
 `python TORlights.py --setcolor` --- Pick a new resting color 

With the EXE, run these from PowerShell in the same folder, for example `.\TORlights.exe --test`.

SETTINGS:

Resting color is saved at `%APPDATA%\TORlights\config.json`. Delete the file to be asked again.

Other settings are at the top of `TORlights.py`as follows: 

| setting | default | info |
||||
| `POLL_SECONDS` | 10 | how often to scan the NWS |
| `BLINKS` | 3 | red blinks for a normal warning |
| `QUIET_HOURS` | 5 | hours without warnings before the next one gets a longer blink |
| `LONG_BLINK_SECONDS` | 5 | length of attention-grabbing alert |
| `DEVICES` | `["chromalink"]` | which Chroma device types to flash |

BUILDING THE EXE:

do

python -m pip install pyinstaller requests
python -m PyInstaller --onefile TORlights.py

The .EXE will be in the `dist` folder. Just make sure not to use `--noconsole`, because the first-run color prompt needs the console.

TROUBLESHOOTING:

- NOTHING BLINKS: Check that Synapse is running and Chroma Connect is on. Run with `--test` to confirm the connection. If your device isn't detected, try adding other device types such as `"keyboard"` to `DEVICES`.
- `KeyError: 'uri'` ON STARTUP: Chroma rejected the session. Close any other copy of the program, wait ~15 seconds for the old session to expire and retry. Restarting Synapse also helps.
- LIGHTS STROBE WHITE AFTER CLOSING: X-ing out to close the program prevents a clean shutdown. Press Ctrl+C in the window instead, or wait a few seconds for the Monster app to regain control.
- RESTING COLOR LOOKS DIM: Chroma can output less brightness than the Monster app. Raise the first number of your color toward 255, using `--setcolor`.



Coded by Jack Zwolinski. Weather data from the National Weather Service.

&copy; 2026 jumpwx. All rights reserved.
