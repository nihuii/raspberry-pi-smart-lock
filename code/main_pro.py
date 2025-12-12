# main.py
# -*- coding: utf-8 -*-
#!/usr/bin/python
import RPi.GPIO as GPIO
import time
import config

# 导入拆分后的模块
from keypad import MatrixKeypad
from servo import ServoLock
from potentiometer import PotentiometerSensor
from face_auth import FaceRecognizer
from nfc_module import NFCReader  # 新增 NFC 模块

def main():
    print("=== 树莓派智能门锁系统 (NFC集成版) ===")
    
    # 1. 全局GPIO设置
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)

    # 2. 实例化硬件模块
    try:
        keypad = MatrixKeypad()
        servo = ServoLock()
        pot = PotentiometerSensor()
        nfc_reader = NFCReader() # 实例化 NFC
        
        # 3. 初始化硬件
        keypad.setup()
        servo.setup()
        pot.setup()
        nfc_reader.setup() # 初始化 NFC
        
        # 4. 加载人脸识别 (耗时较长，显示加载中)
        face_system = FaceRecognizer()
        
    except Exception as e:
        print(f"[错误] 硬件初始化失败: {e}")
        GPIO.cleanup()
        return

    # 5. 系统状态变量
    input_password = ""   # 存储用户输入的密码
    is_locked = True      # 软件记录的锁状态
    
    # 读取初始电位器状态，同步锁状态
    initial_pot = pot.get_status()
    if initial_pot is True:
        print("[状态] 初始检测：门已开启")
        is_locked = False
    else:
        print("[状态] 初始检测：门已关闭")
        is_locked = True
        servo.close() # 确保舵机归位

    print("\n--- 系统就绪 ---")
    print("| A键: 密码 | B键: 人脸 | 刷卡: NFC | #键: 关锁 |")
    print("| 旋转电位器: 模拟手动开关门 |")

    try:
        while True:
            # --- 任务1: 监测电位器 (模拟手动开关) ---
            current_pot = pot.get_status()
            if current_pot is not None:
                # 状态不一致时，以硬件状态为准
                if current_pot == False and not is_locked:
                    print("[硬件事件] 手动关锁")
                    servo.close()
                    is_locked = True
                elif current_pot == True and is_locked:
                    print("[硬件事件] 手动开锁")
                    is_locked = False

            # --- 任务2: 监测 NFC 刷卡 (新增) ---
            # detect_card 内部有极短延时，不会阻塞
            nfc_result = nfc_reader.detect_card()
            if nfc_result:
                print(f"\n>> NFC 验证通过: {nfc_result}")
                servo.open()
                is_locked = False
                # 防止重复刷卡，简单延时
                time.sleep(1)

            # --- 任务3: 监测键盘输入 ---
            key = keypad.get_key()
            if key:
                print(f"按键: {key}")

                # [逻辑 A] 密码开锁
                if key == 'A':
                    print("\n>> 请输入4位密码:")
                    input_password = ""
                    while True:
                        sub_key = keypad.get_key()
                        if sub_key:
                            if sub_key == '#': # 退出密码模式
                                print("\n已取消")
                                input_password = ""
                                break
                            
                            input_password += sub_key
                            print("*", end="", flush=True) # 掩码显示
                            
                            if len(input_password) == 4:
                                print("") # 换行
                                if input_password == config.PASSWORD:
                                    print(">> 密码正确，开锁！")
                                    servo.open()
                                    is_locked = False
                                else:
                                    print(">> 密码错误！")
                                input_password = ""
                                break # 退出内层循环

                # [逻辑 B] 人脸开锁
                elif key == 'B':
                    print("\n>> 准备进行人脸识别...")
                    user_name = face_system.recognize_once()
                    if user_name:
                        print(f">> 验证通过，欢迎 {user_name}！")
                        servo.open()
                        is_locked = False
                    else:
                        print(">> 验证失败或超时")

                # [逻辑 #] 一键关锁 / 重置
                elif key == '#':
                    print("\n>> 系统关锁")
                    servo.close()
                    is_locked = True
                    input_password = "" # 清空缓存

            # 降低CPU占用
            time.sleep(0.05)

    except KeyboardInterrupt:
        print("\n[退出] 用户中断程序")
    finally:
        print("[清理] 释放资源...")
        if 'nfc_reader' in locals():
            nfc_reader.cleanup()
        servo.cleanup()
        GPIO.cleanup()

if __name__ == "__main__":
    main()