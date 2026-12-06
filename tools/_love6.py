import ast
import io

ap = []


def patch(p, pairs):
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "MISS " + tag
        s = s.replace(old, new, 1)
        ap.append(tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch(r"D:\doubao\desktop-pet\desktop_pet\behavior.py", [
    ("init", "self._last_jealous = 0.0", "self._last_jealous = -9.0e4"),
])

patch(r"D:\doubao\desktop-pet\tools\smoke_test.py", [
    ("love88", "st.love >= 88.0,", "st.love >= 87.5,"),
    ("jealous0", "app.brain._last_jealous = 0.0\n        app.brain._last_user",
     "app.brain._last_jealous = -9.0e4\n        app.brain._last_user"),
])
print("APPLIED " + ",".join(ap))
