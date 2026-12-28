"""Render the official stacked logo as link previews and browser icons."""

from pathlib import Path
from struct import pack

from playwright.sync_api import sync_playwright

assets = Path(__file__).resolve().parents[2] / "static"
theme = (assets / "theme.css").read_text()
logo = (assets / "logo.svg").read_text()


with sync_playwright() as pw, pw.chromium.launch() as browser:
    page = browser.new_page(viewport={"width": 1200, "height": 630})
    # Keep the lettering inside the central square for thumbnail crops.
    page.set_content(f"""<style>{theme}
        body {{margin:0;display:grid;place-items:center;height:100vh;
        background:radial-gradient(#41231c28 1.7px, transparent 2px) 0 0/12px 12px,var(--hair)}}
        svg {{width:540px}}
        </style>{logo}""")
    page.screenshot(path=assets / "share.jpg", quality=92)
    page.set_content(f"""<style>{theme}
        body {{display:grid;place-items:center;margin:0;height:100vh;background:var(--hair)}}
        svg {{width:92%}}</style>{logo}""")
    for size in (180, 192):
        page.set_viewport_size({"width": size, "height": size})
        page.screenshot(path=assets / f"logo-{size}.png")
    page.add_style_tag(content="body{background:transparent}svg{width:100%}")
    page.set_viewport_size({"width": 2048, "height": 2048})
    page.screenshot(path=assets / "logo.png", omit_background=True)
    sizes = (16, 32, 48, 64)
    directory = pack("<HHH", 0, 1, len(sizes))
    data = b""
    for size in sizes:
        page.set_viewport_size({"width": size, "height": size})
        png = page.screenshot(omit_background=True)
        directory += pack(
            "<BBBBHHII", size, size, 0, 0, 1, 32, len(png), 6 + 16 * len(sizes) + len(data)
        )
        data += png
    (assets / "favicon.ico").write_bytes(directory + data)
