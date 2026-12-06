import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\partner.py"
s = io.open(p, encoding="utf-8").read()

old = """        else:                                   # stay
            self.stay_left -= dt
            # 站到他旁边：他挪走就跟过去，免得被落下
            want = pet.x - self.win.width - GAP * s if self.side > 0 else pet.x + pet.width + GAP * s
            limit = work[0] + 4 if self.side < 0 else work[2] - self.win.width - 4
            if self.side > 0:
                want = max(want, work[0] + 4)
            else:
                want = min(want, limit)
"""
new = """        else:                                   # stay
            self.stay_left -= dt
            # 站到他旁边：他挪走就跟过去，免得被落下
            need = self.win.width + GAP * s
            left_room = pet.x - work[0]
            right_room = work[2] - (pet.x + pet.width)
            if self.side > 0:
                if left_room < need <= right_room:
                    self.side = -1
            elif right_room < need <= left_room:
                self.side = 1
            want = pet.x - self.win.width - GAP * s if self.side > 0 else pet.x + pet.width + GAP * s
            want = max(work[0] + 4, min(want, work[2] - self.win.width - 4))
"""
assert old in s
s = s.replace(old, new, 1)
s = s.replace("p.spin = 0.42 if pet_cx > me_cx else -0.42",
              "p.spin = 0.50 if pet_cx > me_cx else -0.50", 1)
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)

q = r"D:\doubao\desktop-pet\desktop_pet\behavior.py"
t = io.open(q, encoding="utf-8").read()
t2 = t.replace('self._face_her = -0.42 if side > 0 else 0.42',
               'self._face_her = -0.50 if side > 0 else 0.50', 1)
assert t2 != t
ast.parse(t2)
io.open(q, "w", encoding="utf-8", newline="\n").write(t2)
print("OK")
