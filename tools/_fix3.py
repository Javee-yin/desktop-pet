import ast
import io
import re

root = r"D:\doubao\desktop-pet"
changed = []

for rel, old, new in [
    (r"desktop_pet\app.py", 'VERSION = "2.10.0"', 'VERSION = "2.10.1"'),
    (r"desktop_pet\__init__.py", '__version__ = "2.10.0"', '__version__ = "2.10.1"'),
]:
    p = root + "\\" + rel
    s = io.open(p, encoding="utf-8").read()
    assert old in s, rel
    s = s.replace(old, new, 1)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    changed.append(rel)

p = root + r"\README.md"
s = io.open(p, encoding="utf-8").read()
m = re.search(r"^#+ .*$", s, re.M)
line = "\n> 2.10.1：她就在旁边时不再说“有点想她”；他/她站在一起会偏头看向对方；她走起来更快（不再慢吞吞横穿桌面）。\n"
if "2.10.1" not in s:
    idx = s.find("\n", m.end()) + 1
    s = s[:idx] + line + s[idx:]
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)
    changed.append("README.md")

print("OK " + " ".join(changed))
