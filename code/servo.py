# servo.py
# -*- coding: utf-8 -*-
import RPi.GPIO as GPIO
import time
import config

class ServoLock:
    """SG90 舵机控制类"""
    
    def __init__(self):
        self.pin = config.SERVO_PIN
        self.pwm = None

    def setup(self):
        """初始化舵机PWM信号"""
        GPIO.setup(self.pin, GPIO.OUT)
        # SG90 需要 50Hz 的频率
        self.pwm = GPIO.PWM(self.pin, 50)
        self.pwm.start(0)

    def _set_angle(self, angle):
        """
        将舵机转动到指定角度
        角度范围 0-180 -> 占空比 2.5% - 12.5%
        """
        if angle < 0: angle = 0
        if angle > 180: angle = 180
        
        duty_cycle = 2.5 + (angle / 180.0) * 10.0
        self.pwm.ChangeDutyCycle(duty_cycle)
        time.sleep(0.5)  # 等待舵机转动到位
        self.pwm.ChangeDutyCycle(0)  # 信号归零，防止抖动和过热

    def open(self):
        """开锁动作"""
        print("[舵机] 执行开锁...")
        self._set_angle(config.UNLOCK_ANGLE)

    def close(self):
        """关锁动作"""
        print("[舵机] 执行关锁...")
        self._set_angle(config.LOCK_ANGLE)
    
    def cleanup(self):
        """清理PWM资源"""
        if self.pwm:
            self.pwm.stop()