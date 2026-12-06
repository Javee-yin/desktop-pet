import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


# 她走的时候是 withdraw 藏的，下次来必须重新 show 出来，否则人回来了窗口还是隐藏的
rep("ensure", """    def _ensure_window(self) -> None:
        if self.win is not None and self.win.root.winfo_exists():
            return""",
    """    def _ensure_window(self) -> None:
        if self.win is not None and self.win.root.winfo_exists():
            self._show()
            return""")

rep("summon", """        self._ensure_window()
        assert self.win is not None""",
    """        self._ensure_window()
        assert self.win is not None
        self._show()""")

rep("show", """    def summon(self) -> bool:""",
    """    def _show(self) -> None:
        \"\"\"上次离开时 withdraw 过，这次得重新显示出来。\"\"\"
        if self.win is None:
            return
        try:
            self.win.root.deiconify()
            self.win.root.attributes("-topmost", True)
            self.win.root.lift()
        except tk.TclError:
            pass

    def summon(self) -> bool:""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("OK " + ",".join(ap))
