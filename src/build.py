#!/usr/bin/env python3
"""Monta index.html a partir de template.html + data.json + brmap.json + metas.json."""
import base64, json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
rd = lambda f: open(os.path.join(d, f), encoding="utf-8").read()
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(d, "index.html")
goals = rd("metas.json") if os.path.exists(os.path.join(d, "metas.json")) else "{}"
html = (rd("template.html").replace("/*__DATA__*/null", rd("data.json").replace("</", "<\\/"))
        .replace("/*__MAP__*/null", rd("brmap.json")).replace("/*__GOALS__*/{}", goals)
        .replace("/*__LOGO__*/", "data:image/webp;base64," + base64.b64encode(open(os.path.join(d, "logo.webp"), "rb").read()).decode()))
open(out, "w", encoding="utf-8").write(html)
print("ok", out, len(html))
