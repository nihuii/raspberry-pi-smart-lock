#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树莓派智能门锁系统 - 集成MQTT远程控制 + NFC版
功能：本地控制（键盘、人脸、NFC）+ 远程控制（MQTT）
"""

import RPi.GPIO as GPIO
import time
import json
import ssl
import threading
import paho.mqtt.client as mqtt

import config
from keypad import MatrixKeypad
from servo import ServoLock
from potentiometer import PotentiometerSensor
from face_auth import FaceRecognizer
from nfc_module import NFCReader  # 新增 NFC 模块
from mqtt_config import (
    MQTT_BROKER, MQTT_PORT, MQTT_USER, MQTT_PASSWORD,
    TOPIC_CMD, TOPIC_STATUS, USE_TLS, CLIENT_ID
)


class SmartLockSystem:
    """智能门锁系统主类"""

    def __init__(self):
        # 系统状态
        self.is_locked = True
        self.input_password = ""
        self.mqtt_client = None
        self.mqtt_connected = False

        # 硬件模块（稍后初始化）
        self.keypad = None
        self.servo = None
        self.pot = None
        self.face_system = None
        self.nfc = None  # NFC 对象

    def setup_hardware(self):
        """初始化硬件"""
        print("[系统] 初始化GPIO...")
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)

        print("[系统] 初始化键盘...")
        self.keypad = MatrixKeypad()
        self.keypad.setup()

        print("[系统] 初始化舵机...")
        self.servo = ServoLock()
        self.servo.setup()

        print("[系统] 初始化电位器...")
        self.pot = PotentiometerSensor()
        self.pot.setup()

        print("[系统] 初始化NFC模块...")
        self.nfc = NFCReader()
        self.nfc.setup()

        print("[系统] 加载人脸识别（请稍候）...")
        self.face_system = FaceRecognizer()

        # 同步初始状态
        initial_pot = self.pot.get_status()
        if initial_pot is True:
            print("[状态] 初始检测：门已开启")
            self.is_locked = False
        else:
            print("[状态] 初始检测：门已关闭")
            self.is_locked = True
            self.servo.close()

    def setup_mqtt(self):
        """初始化MQTT连接"""
        print(f"[MQTT] 正在连接 {MQTT_BROKER}:{MQTT_PORT}...")

        self.mqtt_client = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv311)
        self.mqtt_client.username_pw_set(MQTT_USER, MQTT_PASSWORD)

        if USE_TLS:
            self.mqtt_client.tls_set(
                ca_certs=None,
                certfile=None,
                keyfile=None,
                cert_reqs=ssl.CERT_REQUIRED,
                tls_version=ssl.PROTOCOL_TLS
            )

        # 设置回调
        self.mqtt_client.on_connect = self._on_mqtt_connect
        self.mqtt_client.on_disconnect = self._on_mqtt_disconnect
        self.mqtt_client.on_message = self._on_mqtt_message

        # 遗嘱消息
        will_msg = json.dumps({"status": "offline", "device": CLIENT_ID})
        self.mqtt_client.will_set(TOPIC_STATUS, will_msg, qos=1, retain=True)

        try:
            self.mqtt_client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
            self.mqtt_client.loop_start()  # 后台线程处理MQTT
        except Exception as e:
            print(f"[MQTT] 连接失败: {e}")
            print("[MQTT] 系统将继续运行，仅本地控制可用")

    def _on_mqtt_connect(self, client, userdata, flags, rc):
        """MQTT连接回调"""
        if rc == 0:
            print("[MQTT] 已连接到EMQX Cloud")
            self.mqtt_connected = True
            client.subscribe(TOPIC_CMD, qos=1)
            print(f"[MQTT] 已订阅: {TOPIC_CMD}")
            self.publish_status("系统启动")
        else:
            print(f"[MQTT] 连接失败，错误码: {rc}")

    def _on_mqtt_disconnect(self, client, userdata, rc):
        """MQTT断开回调"""
        self.mqtt_connected = False
        print(f"[MQTT] 连接断开 (rc={rc})")

    def _on_mqtt_message(self, client, userdata, msg):
        """MQTT消息回调"""
        try:
            payload = json.loads(msg.payload.decode('utf-8'))
            print(f"[MQTT] 收到指令: {payload}")

            cmd = payload.get("cmd", "")
            source = payload.get("source", "小程序")

            if cmd == "unlock":
                print(f"[远程] 开锁指令，来源: {source}")
                self.unlock(f"远程开锁({source})")

            elif cmd == "lock":
                print(f"[远程] 关锁指令，来源: {source}")
                self.lock(f"远程关锁({source})")

            elif cmd == "status":
                self.publish_status("状态查询")

        except Exception as e:
            print(f"[MQTT] 消息处理错误: {e}")

    def publish_status(self, action=""):
        """发布门锁状态"""
        if self.mqtt_client and self.mqtt_connected:
            status = "locked" if self.is_locked else "unlocked"
            message = {
                "status": status,
                "action": action,
                "timestamp": int(time.time()),
                "device": CLIENT_ID
            }
            self.mqtt_client.publish(TOPIC_STATUS, json.dumps(message), qos=1)
            print(f"[MQTT] 状态上报: {status}")

    def unlock(self, reason=""):
        """开锁"""
        if self.is_locked:
            self.servo.open()
            self.is_locked = False
            print(f"[门锁] 已开锁 - {reason}")
            self.publish_status(reason)

    def lock(self, reason=""):
        """关锁"""
        if not self.is_locked:
            self.servo.close()
            self.is_locked = True
            print(f"[门锁] 已关锁 - {reason}")
            self.publish_status(reason)

    def handle_potentiometer(self):
        """处理电位器（手动开关检测）"""
        current_pot = self.pot.get_status()
        if current_pot is not None:
            if current_pot == False and not self.is_locked:
                print("[硬件] 手动关锁")
                self.lock("手动关锁")
            elif current_pot == True and self.is_locked:
                print("[硬件] 手动开锁")
                self.is_locked = False
                self.publish_status("手动开锁")
    
    def handle_nfc(self):
        """处理 NFC 刷卡 (新增)"""
        # detect_card 为非阻塞设计 (timeout=0.05s)
        nfc_result = self.nfc.detect_card()
        if nfc_result:
            print(f"\n>> NFC 验证通过: {nfc_result}")
            # 如果门是锁着的，或者想刷新状态，都执行开锁
            self.unlock(f"NFC开锁[{nfc_result}]")
            # 简单的防重复刷卡延时
            time.sleep(1)

    def handle_keypad(self):
        """处理键盘输入"""
        key = self.keypad.get_key()
        if not key:
            return

        print(f"按键: {key}")

        # A键 - 密码开锁
        if key == 'A':
            self._handle_password_mode()

        # B键 - 人脸开锁
        elif key == 'B':
            self._handle_face_mode()

        # #键 - 关锁
        elif key == '#':
            print("\n>> 系统关锁")
            self.lock("键盘关锁")
            self.input_password = ""

    def _handle_password_mode(self):
        """密码输入模式"""
        print("\n>> 请输入4位密码:")
        self.input_password = ""

        while True:
            sub_key = self.keypad.get_key()
            if sub_key:
                if sub_key == '#':
                    print("\n已取消")
                    self.input_password = ""
                    break

                self.input_password += sub_key
                print("*", end="", flush=True)

                if len(self.input_password) == 4:
                    print("")
                    if self.input_password == config.PASSWORD:
                        print(">> 密码正确，开锁！")
                        self.unlock("密码开锁")
                    else:
                        print(">> 密码错误！")
                    self.input_password = ""
                    break

            time.sleep(0.05)

    def _handle_face_mode(self):
        """人脸识别模式"""
        print("\n>> 准备进行人脸识别...")
        user_name = self.face_system.recognize_once()
        if user_name:
            print(f">> 验证通过，欢迎 {user_name}！")
            self.unlock(f"人脸开锁({user_name})")
        else:
            print(">> 验证失败或超时")

    def run(self):
        """主循环"""
        print("=" * 50)
        print("    树莓派智能门锁系统 (MQTT + NFC)")
        print("=" * 50)

        try:
            self.setup_hardware()
            self.setup_mqtt()

            print("\n--- 系统就绪 ---")
            print("| A键: 密码 | B键: 人脸 | 刷卡: NFC | #键: 关锁 |")
            print("| 支持小程序远程控制 |")
            print("-" * 50)

            while True:
                self.handle_potentiometer()
                self.handle_nfc()  # 检查 NFC
                self.handle_keypad()
                time.sleep(0.05)

        except KeyboardInterrupt:
            print("\n[退出] 用户中断")
        finally:
            self.cleanup()

    def cleanup(self):
        """清理资源"""
        print("[清理] 释放资源...")
        if self.mqtt_client:
            self.publish_status("系统关闭")
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        
        if self.nfc:
            self.nfc.cleanup()
            
        if self.servo:
            self.servo.cleanup()
        GPIO.cleanup()


if __name__ == "__main__":
    system = SmartLockSystem()
    system.run()