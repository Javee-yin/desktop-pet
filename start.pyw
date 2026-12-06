"""双击启动入口（用 pythonw 运行，不弹黑色控制台窗口）。"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from desktop_pet.app import main

main()
