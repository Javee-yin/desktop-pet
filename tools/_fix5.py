import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\behavior.py"
s = io.open(p, encoding="utf-8").read()
ap = []


def rep(tag, old, new):
    global s
    assert old in s, "MISS " + tag
    s = s.replace(old, new, 1)
    ap.append(tag)


# 她在的时候别乱跑，站一起
rep("nomove", """                if self.auto_move and self.stats.energy > 18 and random.random() < 0.55:""",
    """                if (self.auto_move and not self.partner_here
                        and self.stats.energy > 18 and random.random() < 0.55):""")

# 她在的时候别说"有点无聊"，说点像情侣的
rep("line", """                if (self.stats.confessed and not self.partner_here
                        and random.random() < 0.35):""",
    """                if self.partner_here:
                    self.say(random.choice(("gf_near", "gf_love", "gf_woo")), 2.6)
                elif (self.stats.confessed and not self.partner_here
                        and random.random() < 0.35):""")

ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("OK " + ",".join(ap))
