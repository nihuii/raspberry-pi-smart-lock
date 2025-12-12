# potentiometer.py
# -*- coding: utf-8 -*-
import RPi.GPIO as GPIO
import time
import config

class PotentiometerSensor:
    """B1K 电位器状态监测类 (无ADC模式)"""
    
    def __init__(self):
        self.pin = config.POTENTIOMETER_PIN

    def setup(self):
        """初始化引脚为输入模式"""
        # 使用上拉电阻，防止悬空时信号不确定
        GPIO.setup(self.pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)

    def get_status(self):
        """
        获取物理旋钮的状态
        返回: 
           True  -> 高电平 (开锁状态)
           False -> 低电平 (关锁状态)
           None  -> 信号不稳定
        """
        # 简单的软件去抖动：连续读取两次
        state_first = GPIO.input(self.pin)
        time.sleep(0.02)
        state_second = GPIO.input(self.pin)
        
        if state_first == state_second:
            return state_first == GPIO.HIGH
        
        return None  # 两次读取不一致，忽略