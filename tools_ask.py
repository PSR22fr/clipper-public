"""ask.py SITE PROMPT_FILE OUT_FILE - send a long prompt from a file through webai (ds/gem/px)."""
import sys
sys.path.insert(0, r"C:\Users\rauna\Code\webai")
import ai
site, pf, out = sys.argv[1:4]
if not ai.up():
    ai.start()
text = ai.ask(site, open(pf, encoding="utf-8").read(), False, out)
