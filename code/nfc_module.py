# nfc_module.py
# -*- coding: utf-8 -*-
import board
import busio
from adafruit_pn532.i2c import PN532_I2C
import binascii
import os
import time

class NFCReader:
    """
    NFC 读卡器模块 (封装 PN532)
    功能: 
    1. 识别 S50 卡特定扇区暗号
    2. 识别白名单内的手机/UID
    """
    
    # --- 配置参数 ---
    BLOCK_NUM = 4                        # 验证扇区1的第4块
    SECTOR_KEY = b'\xFF\xFF\xFF\xFF\xFF\xFF' # 扇区密码 A
    SECRET_CODE = b'MyHome_SecureKey'    # 自定义暗号 (16字节)
    ACCESS_FILE = "phone_whitelist.txt"  # 白名单文件路径

    def __init__(self):
        self.pn532 = None
        self.i2c = None
        self.authorized_phones = set()
        self.load_whitelist()

    def setup(self):
        """初始化 I2C 和 PN532"""
        try:
            # 显式定义引脚 (Raspberry Pi GPIO 2, 3)
            self.i2c = busio.I2C(board.SCL, board.SDA)
            self.pn532 = PN532_I2C(self.i2c, debug=False)
            self.pn532.SAM_configuration()
            
            # 获取版本以确认连接
            ic, ver, rev, support = self.pn532.firmware_version
            print(f"[NFC] 初始化成功: PN532 v{ver}.{rev}")
            return True
        except Exception as e:
            print(f"[错误] NFC 初始化失败: {e}")
            return False

    def load_whitelist(self):
        """加载白名单"""
        if not os.path.exists(self.ACCESS_FILE):
            # 如果文件不存在，创建一个空文件
            try:
                open(self.ACCESS_FILE, 'w').close()
            except:
                pass
            return
        
        try:
            with open(self.ACCESS_FILE, 'r') as f:
                for line in f:
                    uid = line.strip()
                    if uid:
                        self.authorized_phones.add(uid)
            print(f"[NFC] 已加载 {len(self.authorized_phones)} 个白名单UID")
        except Exception as e:
            print(f"[NFC] 白名单加载错误: {e}")

    def detect_card(self):
        """
        检测是否有卡片并在有效时返回验证信息
        返回: 
            str: 验证通过的原因 (例如 "S50卡" 或 "手机UID:XXXX")
            None: 未检测到卡片或验证失败
        注意: 设置了极短的 timeout 以免阻塞主线程
        """
        try:
            # timeout 设置为 0.05秒，避免阻塞主循环太久影响键盘响应
            uid_raw = self.pn532.read_passive_target(timeout=0.05)
            
            if uid_raw:
                uid_str = binascii.hexlify(uid_raw).decode().upper()
                
                # 策略 A: S50 扇区验证
                try:
                    # 尝试验证密码
                    if self.pn532.mifare_classic_authenticate_block(uid_raw, self.BLOCK_NUM, 0x60, self.SECTOR_KEY):
                        data = self.pn532.mifare_classic_read_block(self.BLOCK_NUM)
                        if data == self.SECRET_CODE:
                            return "S50加密卡"
                except Exception:
                    pass # 如果读取扇区出错（例如是手机），则跳过继续检查白名单

                # 策略 B: 白名单 UID 验证
                if uid_str in self.authorized_phones:
                    return f"手机/标签({uid_str})"
                
                # 调试用：打印未授权的卡
                # print(f"[NFC] 检测到未授权 UID: {uid_str}")
                
        except RuntimeError:
            # I2C 通信偶尔会超时，忽略即可
            pass
        except Exception as e:
            print(f"[NFC] 读取异常: {e}")

        return None

    def cleanup(self):
        """释放资源"""
        if self.i2c:
            try:
                self.i2c.deinit()
                print("[NFC] 资源已释放")
            except Exception as e:
                print(f"[NFC] 资源释放错误: {e}")