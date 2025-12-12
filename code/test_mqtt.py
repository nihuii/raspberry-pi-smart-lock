#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
MQTT连接测试脚本
用于验证EMQX Cloud配置是否正确
"""

import sys
import time

try:
    import paho.mqtt.client as mqtt
except ImportError:
    print("❌ 错误：未安装 paho-mqtt 库")
    print("请运行：pip3 install paho-mqtt")
    sys.exit(1)

# 导入配置
try:
    from mqtt_config import (
        MQTT_BROKER, MQTT_PORT, MQTT_USER, MQTT_PASSWORD,
        TOPIC_CMD, TOPIC_STATUS, USE_TLS, CLIENT_ID
    )
except ImportError:
    print("❌ 错误：无法导入 mqtt_config.py")
    print("请确保 mqtt_config.py 文件存在且配置正确")
    sys.exit(1)

# 测试结果
test_results = {
    "连接到EMQX": False,
    "订阅Topic": False,
    "发布消息": False,
    "接收消息": False
}

received_message = False


def on_connect(client, userdata, flags, rc):
    """连接回调"""
    if rc == 0:
        print("✅ 成功连接到EMQX Cloud")
        test_results["连接到EMQX"] = True

        # 订阅测试Topic
        result = client.subscribe(TOPIC_STATUS, qos=1)
        if result[0] == 0:
            print(f"✅ 成功订阅Topic: {TOPIC_STATUS}")
            test_results["订阅Topic"] = True
        else:
            print(f"❌ 订阅失败，错误码: {result[0]}")
    else:
        print(f"❌ 连接失败，错误码: {rc}")
        error_messages = {
            1: "协议版本不正确",
            2: "无效的客户端标识符",
            3: "服务器不可用",
            4: "用户名或密码错误",
            5: "未授权"
        }
        print(f"   原因: {error_messages.get(rc, '未知错误')}")


def on_disconnect(client, userdata, rc):
    """断开连接回调"""
    if rc != 0:
        print(f"⚠️  意外断开连接，错误码: {rc}")


def on_message(client, userdata, msg):
    """接收消息回调"""
    global received_message
    print(f"✅ 接收到消息: Topic={msg.topic}, Payload={msg.payload.decode()}")
    test_results["接收消息"] = True
    received_message = True


def on_publish(client, userdata, mid):
    """发布消息回调"""
    print(f"✅ 消息发布成功 (mid={mid})")
    test_results["发布消息"] = True


def run_test():
    """运行测试"""
    print("=" * 60)
    print("           MQTT连接测试")
    print("=" * 60)
    print(f"\n📋 配置信息：")
    print(f"   Broker: {MQTT_BROKER}")
    print(f"   端口: {MQTT_PORT}")
    print(f"   用户名: {MQTT_USER}")
    print(f"   密码: {'*' * len(MQTT_PASSWORD)}")
    print(f"   TLS: {USE_TLS}")
    print(f"   客户端ID: {CLIENT_ID}")
    print(f"\n🔄 开始测试...\n")

    # 创建客户端
    client = mqtt.Client(client_id=f"{CLIENT_ID}_test", protocol=mqtt.MQTTv311)
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)

    # 配置TLS
    if USE_TLS:
        import ssl
        try:
            client.tls_set(
                ca_certs=None,
                certfile=None,
                keyfile=None,
                cert_reqs=ssl.CERT_REQUIRED,
                tls_version=ssl.PROTOCOL_TLS
            )
            print("🔒 已启用TLS加密")
        except Exception as e:
            print(f"⚠️  TLS配置警告: {e}")
            print("   将尝试继续连接...")

    # 设置回调
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.on_publish = on_publish

    try:
        # 测试1：连接
        print(f"\n📡 测试1: 连接到 {MQTT_BROKER}:{MQTT_PORT}...")
        client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
        client.loop_start()

        # 等待连接
        time.sleep(2)

        if not test_results["连接到EMQX"]:
            print("\n❌ 连接失败，终止测试")
            client.loop_stop()
            return False

        # 测试2：发布消息
        print(f"\n📤 测试2: 发布测试消息到 {TOPIC_STATUS}...")
        import json
        test_message = json.dumps({
            "status": "test",
            "timestamp": int(time.time()),
            "message": "MQTT测试消息"
        })
        result = client.publish(TOPIC_STATUS, test_message, qos=1)

        # 等待发布完成
        time.sleep(2)

        # 测试3：接收消息
        print(f"\n📥 测试3: 等待接收消息...")
        time.sleep(3)

        if not received_message:
            print("⚠️  未接收到自己发布的消息（可能是订阅延迟或ACL权限问题）")

        # 断开连接
        client.loop_stop()
        client.disconnect()

        # 显示测试结果
        print("\n" + "=" * 60)
        print("           测试结果")
        print("=" * 60)

        all_passed = True
        for test_name, result in test_results.items():
            status = "✅ 通过" if result else "❌ 失败"
            print(f"{status} - {test_name}")
            if not result:
                all_passed = False

        print("\n" + "=" * 60)

        if all_passed:
            print("\n🎉 恭喜！所有测试通过，MQTT配置正确！")
            print("\n下一步：")
            print("1. 运行 python3 main_mqtt.py 启动完整系统")
            print("2. 或配置systemd服务实现开机自启")
            return True
        else:
            print("\n⚠️  部分测试失败，请检查配置")
            print("\n常见问题：")
            print("1. 连接失败 → 检查MQTT_BROKER地址和端口")
            print("2. 用户名/密码错误 → 检查EMQX Cloud用户配置")
            print("3. 未收到消息 → 检查ACL权限配置")
            return False

    except Exception as e:
        print(f"\n❌ 测试异常: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_test()
    sys.exit(0 if success else 1)
