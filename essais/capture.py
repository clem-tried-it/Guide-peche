# Capture la page de rendu en PNG. Usage : python3 capture.py rendu.html rendu.png
import sys, pathlib
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome")
    pg = b.new_page(device_scale_factor=2, viewport={"width": 870, "height": 600})
    pg.goto(pathlib.Path(sys.argv[1]).resolve().as_uri())
    pg.wait_for_timeout(400)
    pg.screenshot(path=sys.argv[2], full_page=True)
    b.close()
