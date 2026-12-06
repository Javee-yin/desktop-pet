import ast
import io

ROOT = r"D:\doubao\desktop-pet\desktop_pet"
ap = []


def patch(fname, pairs):
    p = ROOT + "\\" + fname
    s = io.open(p, encoding="utf-8").read()
    for tag, old, new in pairs:
        assert old in s, "%s MISS %s" % (fname, tag)
        s = s.replace(old, new, 1)
        ap.append(fname + ":" + tag)
    ast.parse(s)
    io.open(p, "w", encoding="utf-8", newline="\n").write(s)


patch("app.py", [
    ("actions",
     """    def action_wash(self) -> None:""",
     """    def action_flower(self) -> None:
        self.brain.give_flower()
        self._touch_panel()

    def action_date(self) -> None:
        self.brain.date()
        self._touch_panel()

    def action_confess(self) -> None:
        self.brain.confess()
        self._touch_panel()

    def action_wash(self) -> None:"""),

    ("about",
     '''            "45 分钟没人理它会喊你起来动动，每到整点报一次时。\\n\\n"''',
     '''            "45 分钟没人理它会喊你起来动动，每到整点报一次时。\\n"
            "送花、约会长恋爱值；恋人到 70 才肯答应表白，成了会撒娇，"
            "晾太久会吃醋背过身。\\n\\n"'''),
])

print("APPLIED:\n" + "\n".join(ap))
