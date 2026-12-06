import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\behavior.py"
s = io.open(p, encoding="utf-8").read()

old = """        self._romance_cool = self.t + random.uniform(8.0, 14.0)
        if random.random() < 0.22:
            # 紧张得蹦一下
            self._enter("jump", JUMP_TIME * 0.8)
            self.say("gf_nervous", 2.2)
            self._love(1.0)
        else:
            self._love(random.uniform(2.5, 4.0))"""
new = """        self._romance_cool = self.t + random.uniform(11.0, 19.0)
        if random.random() < 0.22:
            # 紧张得蹦一下
            self._enter("jump", JUMP_TIME * 0.8)
            self.say("gf_nervous", 2.2)
            self._love(0.8)
        else:
            self._love(random.uniform(1.8, 3.0))"""
assert old in s
s = s.replace(old, new, 1)
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("pacd ok")
