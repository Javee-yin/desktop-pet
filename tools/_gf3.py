"""台词改成“他自己谈恋爱”的口径。"""
import ast
import io

p = r"D:\doubao\desktop-pet\desktop_pet\speech.py"
s = io.open(p, encoding="utf-8").read()

i = s.index('    "flower": [')
j = s.index('    "rope": [')
new = '''    # ---- 恋爱（他自己谈）
    "gf_hi": [
        "你好呀",
        "我又来啦",
        "他今天在吗",
    ],
    "gf_bye": [
        "那我先走啦",
        "下次再来找你",
        "记得想我哦",
    ],
    "gf_pat": [
        "诶…别摸",
        "呀，突然的",
        "他看到了会吃醋的",
    ],
    "gf_yes": [
        "嗯…好呀",
        "（小声）我等这句话很久了",
        "那就…试试看吧",
    ],
    "gf_arrive": [
        "她、她来了！",
        "别看我看她",
        "今天她好像…很好看",
    ],
    "gf_near": [
        "我该说点什么…",
        "站近一点好了",
        "别紧张别紧张",
    ],
    "gf_woo": [
        "你今天真好看",
        "这个…给你",
        "要不要一起走走",
        "我、我给你唱首歌吧",
    ],
    "gf_nervous": [
        "完了完了，我紧张",
        "刚才是不是说错话了",
    ],
    "gf_confess": [
        "那个…我们能在一起吗？",
        "我喜欢你，真的",
        "想每天都见到你",
    ],
    "gf_miss": [
        "她走了…",
        "下次什么时候来呢",
        "刚才应该多说两句的",
    ],
    "gf_love": [
        "嘿嘿",
        "别看了别看了",
        "就这样待一会儿吧",
    ],
    "gf_love_idle": [
        "她今天会来吗",
        "有点想她",
        "我在等她",
    ],
    "gf_wait": [
        "她好久没来了…",
        "是不是生我气了",
    ],
    "gf_jealous": [
        "喂，别乱摸",
        "她是我的",
    ],
'''
s = s[:i] + new + s[j:]
ast.parse(s)
io.open(p, "w", encoding="utf-8", newline="\n").write(s)
print("ok")
