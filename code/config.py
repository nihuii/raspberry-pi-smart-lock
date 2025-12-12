# config.py
# -*- coding: utf-8 -*-

# --- GPIO 引脚定义 (BCM 编码模式) ---

# 1. SG90 舵机 (橙色信号线)
SERVO_PIN = 16

# 2. B1K 电位器 (中点连接，模拟开关锁状态)
# 0 = 低电平 (关锁), 1 = 高电平 (开锁)
POTENTIOMETER_PIN = 27

# 3. 4x4 矩阵键盘
# 行引脚 [Row1, Row2, Row3, Row4]
KEYPAD_ROWS = [23, 24, 25, 12]
# 列引脚 [Col1, Col2, Col3, Col4]
KEYPAD_COLS = [6, 13, 19, 26]

# --- 系统配置 ---

# 正确的开锁密码
PASSWORD = "1234"

# 人脸图片存放目录
KNOWN_FACES_DIR = "known_faces"

# 舵机角度定义
LOCK_ANGLE = 0      # 关锁角度 (0度)
UNLOCK_ANGLE = 180  # 开锁角度 (180度)