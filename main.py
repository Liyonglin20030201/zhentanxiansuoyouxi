#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
侦探线索推理谜题游戏
一款基于Python tkinter的推理冒险游戏
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database.db_init import init_database
from data.default_case import create_default_case
from ui.main_window import main as start_game


def ensure_directories():
    images_dir = os.path.join(os.path.dirname(__file__), 'images')
    if not os.path.exists(images_dir):
        os.makedirs(images_dir)
        print(f"创建图片目录: {images_dir}")


def main():
    print("=" * 50)
    print("       侦探线索推理谜题游戏")
    print("=" * 50)
    print()
    
    ensure_directories()
    
    print("正在初始化数据库...")
    init_database()
    
    print("正在加载案件数据...")
    create_default_case()
    
    print("启动游戏界面...")
    print()
    print("=" * 50)
    print("游戏提示：")
    print("1. 点击场景中闪烁的金色区域收集线索")
    print("2. 使用底部按钮在不同场景间切换")
    print("3. 在有嫌疑人的场景中可以进行对话询问")
    print("4. 收集所有关键证据后可以提出指控")
    print("=" * 50)
    print()
    
    start_game()


if __name__ == '__main__':
    main()
