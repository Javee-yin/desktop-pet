"""关于页文案 + 退出时收走女朋友窗口。"""
import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\app.py"
s = io.open(p, encoding="utf-8").read()

old = '''            "送花、约会长恋爱值；恋人到 70 才肯答应表白，成了会撒娇，"
            "晾太久会吃醋背过身。\\n\\n"'''
new = '''            "它有自己的恋爱：女朋友会自己从屏幕边走过来串门，它自己凑过去示好、"
            "自己表白；心动值到 70 它就憋不住开口了。成了以后她来得更勤。\\n\\n"'''
assert old in s
s = s.replace(old, new, 1)

old2 = '''    def quit(self) -> None:
        self.save_state()'''
new2 = '''    def quit(self) -> None:
        self.save_state()
        try:
            self.partner.dismiss()
        except Exception:
            pass'''
assert old2 in s
s = s.replace(old2, new2, 1)

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
