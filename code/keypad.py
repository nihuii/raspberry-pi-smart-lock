# keypad.py
# -*- coding: utf-8 -*-
import RPi.GPIO as GPIO
import time
import config

class MatrixKeypad:
    """4x4 矩阵键盘驱动类"""
    
    # 键盘布局映射
    KEYPAD_MAP = [
        ['1', '2', '3', 'A'],
        ['4', '5', '6', 'B'],
        ['7', '8', '9', 'C'],
        ['*', '0', '#', 'D']
    ]

    def __init__(self):
        self.rows = config.KEYPAD_ROWS
        self.cols = config.KEYPAD_COLS
        self.last_key_time = 0
        self.debounce_interval = 0.3  # 防抖时间间隔(秒)

    def setup(self):
        """初始化键盘引脚"""
        # 初始状态：全部设置为输入，开启上拉电阻
        for pin in self.rows + self.cols:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    def get_key(self):
        """
        非阻塞式获取按键
        返回: 字符 (例如 '1', 'A') 或 None
        """
        key = None
        
        # --- 第一步：扫描行 ---
        # 将列设置为输出低电平，行保持输入上拉
        # 如果某行读到低电平，说明该行有按键按下
        GPIO.setup(self.cols, GPIO.OUT, initial=GPIO.LOW)
        GPIO.setup(self.rows, GPIO.IN, pull_up_down=GPIO.PUD_UP)
        
        row_index = -1
        for i, pin in enumerate(self.rows):
            if GPIO.input(pin) == GPIO.LOW:
                row_index = i
                break
        
        # 如果没有行被按下，恢复引脚并返回
        if row_index < 0:
            self._reset_pins()
            return None

        # --- 第二步：扫描列 ---
        # 将检测到的行设置为输出高电平，列设置为输入下拉
        # 如果某列读到高电平，说明该列有按键按下
        GPIO.setup(self.rows[row_index], GPIO.OUT, initial=GPIO.HIGH)
        GPIO.setup(self.cols, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
        
        col_index = -1
        for i, pin in enumerate(self.cols):
            if GPIO.input(pin) == GPIO.HIGH:
                col_index = i
                break
        
        # 恢复所有引脚为初始状态
        self._reset_pins()

        # --- 第三步：确认按键并防抖 ---
        if 0 <= row_index < 4 and 0 <= col_index < 4:
            current_time = time.time()
            if current_time - self.last_key_time > self.debounce_interval:
                key = self.KEYPAD_MAP[row_index][col_index]
                self.last_key_time = current_time
                return key
        
        return None

    def _reset_pins(self):
        """内部方法：重置所有引脚为输入上拉模式"""
        for pin in self.rows + self.cols:
            GPIO.setup(pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)