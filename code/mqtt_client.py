#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
树莓派 MQTT 客户端
功能：连接EMQX Cloud，接收远程开锁/关锁指令，上报门锁状态
"""

import json
import time
import ssl
import paho.mqtt.client as mqtt

from mqtt_config import (
    MQTT_BROKER, MQTT_PORT, MQTT_USER, MQTT_PASSWORD,
    TOPIC_CMD, TOPIC_STATUS, USE_TLS, CLIENT_ID
)
from servo import Servo
from config import SERVO_PIN

# 初始化舵机
servo = Servo(SERVO_PIN)
servo.setup()

# 当前门锁状态
lock_status = "locked"


def on_connect(client, userdata, flags, rc):
    """连接回调"""
    if rc == 0:
        print(f"[MQTT] 成功连接到 EMQX Cloud")
        # 订阅指令Topic
        client.subscribe(TOPIC_CMD, qos=1)
        print(f"[MQTT] 已订阅: {TOPIC_CMD}")
        # 上报初始状态
        publish_status(client, "locked", "系统启动")
    else:
        print(f"[MQTT] 连接失败，返回码: {rc}")
        # 常见错误码:
        # 1: 协议版本错误
        # 2: 无效的客户端标识
        # 3: 服务器不可用
        # 4: 用户名或密码错误
        # 5: 未授权


def on_disconnect(client, userdata, rc):
    """断开连接回调"""
    print(f"[MQTT] 连接断开，返回码: {rc}")
    if rc != 0:
        print("[MQTT] 尝试重新连接...")


def on_message(client, userdata, msg):
    """接收消息回调"""
    global lock_status

    try:
        payload = json.loads(msg.payload.decode('utf-8'))
        print(f"[MQTT] 收到消息: {payload}")

        cmd = payload.get("cmd", "")
        source = payload.get("source", "unknown")  # 指令来源

        if cmd == "unlock":
            # 开锁指令
            print(f"[门锁] 收到开锁指令，来源: {source}")
            servo.open()
            lock_status = "unlocked"
            publish_status(client, "unlocked", f"远程开锁({source})")
            print("[门锁] 已开锁")

        elif cmd == "lock":
            # 关锁指令
            print(f"[门锁] 收到关锁指令，来源: {source}")
            servo.close()
            lock_status = "locked"
            publish_status(client, "locked", f"远程关锁({source})")
            print("[门锁] 已关锁")

        elif cmd == "status":
            # 查询状态
            publish_status(client, lock_status, "状态查询")

        else:
            print(f"[MQTT] 未知指令: {cmd}")

    except json.JSONDecodeError:
        print(f"[MQTT] 消息格式错误: {msg.payload}")
    except Exception as e:
        print(f"[MQTT] 处理消息异常: {e}")


def publish_status(client, status, action=""):
    """发布门锁状态"""
    message = {
        "status": status,
        "action": action,
        "timestamp": int(time.time()),
        "device": CLIENT_ID
    }
    client.publish(TOPIC_STATUS, json.dumps(message), qos=1)
    print(f"[MQTT] 状态已上报: {message}")


def create_mqtt_client():
    """创建并配置MQTT客户端"""
    client = mqtt.Client(client_id=CLIENT_ID, protocol=mqtt.MQTTv311)

    # 设置用户名密码
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)

    # 配置TLS（EMQX Cloud要求）
    if USE_TLS:
        client.tls_set(
            ca_certs=None,  # 使用系统CA证书
            certfile=None,
            keyfile=None,
            cert_reqs=ssl.CERT_REQUIRED,
            tls_version=ssl.PROTOCOL_TLS,
            ciphers=None
        )
        # 如果遇到证书验证问题，可以临时关闭验证（仅测试用）
        # client.tls_insecure_set(True)

    # 设置回调函数
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message

    # 设置遗嘱消息（异常断开时发送）
    will_message = json.dumps({
        "status": "offline",
        "timestamp": int(time.time()),
        "device": CLIENT_ID
    })
    client.will_set(TOPIC_STATUS, will_message, qos=1, retain=True)

    return client


def run_mqtt_client():
    """运行MQTT客户端"""
    client = create_mqtt_client()

    try:
        print(f"[MQTT] 正在连接 {MQTT_BROKER}:{MQTT_PORT}...")
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)

        # 启动网络循环（阻塞模式）
        client.loop_forever()

    except KeyboardInterrupt:
        print("\n[MQTT] 用户中断，正在断开连接...")
        publish_status(client, "offline", "用户关闭")
        client.disconnect()
    except Exception as e:
        print(f"[MQTT] 连接异常: {e}")
        raise


if __name__ == "__main__":
    print("=" * 50)
    print("    树莓派智能门锁 MQTT 客户端")
    print("=" * 50)
    run_mqtt_client()
