import re
with open("app.py", "r") as f:
    content = f.read()

def test_repl(old, new, name):
    global content
    if old in content:
        content = content.replace(old, new)
        print(f"✅ {name}")
    else:
        print(f"❌ {name}")

import update_app

# I'll just print if the exact string pdf_old exists in app.py
with open("update_app.py", "r") as f:
    exec(f.read())
