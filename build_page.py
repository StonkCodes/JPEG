#!/usr/bin/env python3
"""
Build the deployable site into dist/.

  template.html + logo-mask.png  ->  dist/index.html   (logo inlined as a data URI)
  vendor.js (from esbuild)       ->  dist/vendor.js

Run `npm run build` to do the esbuild step first, or `python3 build_page.py`
on its own if vendor.js is already built.
"""
import base64, pathlib, shutil, sys

here = pathlib.Path(__file__).parent
dist = here / "dist"
dist.mkdir(exist_ok=True)

# --- logo -> data URI -------------------------------------------------------
mask = here / "logo-mask.png"
if not mask.exists():
    sys.exit("error: logo-mask.png not found")
uri = "data:image/png;base64," + base64.b64encode(mask.read_bytes()).decode("ascii")

tpl = (here / "template.html").read_text()
if "__LOGO_DATA_URI__" not in tpl:
    sys.exit("error: placeholder __LOGO_DATA_URI__ not found in template.html")
html = tpl.replace("__LOGO_DATA_URI__", uri)
(dist / "index.html").write_text(html)

# --- vendor bundle ----------------------------------------------------------
vendor_src = here / "vendor.js"
vendor_out = dist / "vendor.js"
if vendor_src.exists():
    shutil.copyfile(vendor_src, vendor_out)
elif not vendor_out.exists():
    sys.exit("error: vendor.js missing. Run `npm run build` (or `npm install` then "
             "`npx esbuild src/vendor.js --bundle --format=esm --minify "
             "--target=es2020 --define:global=globalThis --outfile=vendor.js`).")

# --- netlify headers --------------------------------------------------------
shutil.copyfile(here / "netlify.toml", dist / "netlify.toml") \
    if (here / "netlify.toml").exists() else None

size_html = (dist / "index.html").stat().st_size
size_js = vendor_out.stat().st_size
print(f"dist/index.html  {size_html/1024:6.1f} KB  (logo inlined, {len(uri)/1024:.1f} KB data URI)")
print(f"dist/vendor.js   {size_js/1024:6.1f} KB")
print("\nready: drag the dist/ folder onto https://app.netlify.com/drop")
