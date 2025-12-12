#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端Flask API服务器
功能：为微信小程序提供HTTP接口，通过MQTT控制树莓派门锁
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import paho.mqtt.publish as publish
import json
import time
import ssl
import secrets
import string
from datetime import datetime, timedelta

# ============== MQTT配置 ==============
# 请根据你的EMQX Cloud配置修改
MQTT_BROKER = "xxxxxxxx.ala.cn-hangzhou.emqxsl.cn"  # 你的EMQX连接地址
MQTT_PORT = 8883                                      # TLS端口
MQTT_USER = "admin"                                   # MQTT用户名
MQTT_PASSWORD = "123456"                              # MQTT密码
TOPIC_CMD = "door/lock/cmd"                           # 指令Topic

USE_TLS = True

# ============== Flask应用配置 ==============
app = Flask(__name__)
CORS(app)  # 允许跨域（微信小程序需要）

# ============== 临时密钥存储 ==============
# 生产环境建议使用Redis或数据库
temp_keys = {}  # 格式: {key: {"expire_time": timestamp, "used": False}}


def send_mqtt_command(command, source="API"):
    """
    发送MQTT指令到树莓派

    Args:
        command: "unlock" 或 "lock"
        source: 指令来源标识

    Returns:
        bool: 是否发送成功
    """
    try:
        message = json.dumps({
            "cmd": command,
            "source": source,
            "timestamp": int(time.time())
        })

        if USE_TLS:
            tls_config = {
                "ca_certs": None,
                "certfile": None,
                "keyfile": None,
                "cert_reqs": ssl.CERT_REQUIRED,
                "tls_version": ssl.PROTOCOL_TLS
            }
        else:
            tls_config = None

        publish.single(
            TOPIC_CMD,
            message,
            hostname=MQTT_BROKER,
            port=MQTT_PORT,
            auth={"username": MQTT_USER, "password": MQTT_PASSWORD},
            tls=tls_config,
            qos=1
        )
        return True
    except Exception as e:
        print(f"[错误] MQTT发送失败: {e}")
        return False


@app.route("/")
def index():
    """首页"""
    return jsonify({
        "service": "智能门锁云端API",
        "version": "1.0",
        "endpoints": [
            "POST /unlock - 直接开锁",
            "POST /lock - 直接关锁",
            "POST /genkey - 生成临时密钥",
            "POST /unlock_with_key - 使用密钥开锁"
        ]
    })


@app.route("/unlock", methods=["POST"])
def unlock():
    """
    接口1: 直接开锁

    请求示例:
    POST /unlock
    {
        "user_id": "user123",  (可选)
        "source": "小程序"     (可选)
    }
    """
    data = request.get_json() or {}
    user_id = data.get("user_id", "未知用户")
    source = data.get("source", "小程序")

    print(f"[API] 收到开锁请求 - 用户:{user_id}, 来源:{source}")

    if send_mqtt_command("unlock", source):
        return jsonify({
            "code": 200,
            "message": "开锁指令已发送",
            "timestamp": int(time.time())
        })
    else:
        return jsonify({
            "code": 500,
            "message": "MQTT发送失败"
        }), 500


@app.route("/lock", methods=["POST"])
def lock():
    """
    接口2: 直接关锁

    请求示例:
    POST /lock
    {
        "user_id": "user123",  (可选)
        "source": "小程序"     (可选)
    }
    """
    data = request.get_json() or {}
    user_id = data.get("user_id", "未知用户")
    source = data.get("source", "小程序")

    print(f"[API] 收到关锁请求 - 用户:{user_id}, 来源:{source}")

    if send_mqtt_command("lock", source):
        return jsonify({
            "code": 200,
            "message": "关锁指令已发送",
            "timestamp": int(time.time())
        })
    else:
        return jsonify({
            "code": 500,
            "message": "MQTT发送失败"
        }), 500


@app.route("/genkey", methods=["POST"])
def generate_key():
    """
    接口3: 生成临时开锁密钥

    请求示例:
    POST /genkey
    {
        "user_id": "user123",     (必须)
        "expire_minutes": 5       (可选，默认5分钟)
    }

    返回示例:
    {
        "code": 200,
        "key": "ABC123DEF456",
        "expire_time": 1234567890,
        "expire_minutes": 5
    }
    """
    data = request.get_json() or {}
    user_id = data.get("user_id")

    if not user_id:
        return jsonify({
            "code": 400,
            "message": "缺少user_id参数"
        }), 400

    # 生成随机密钥（12位大写字母+数字）
    key = ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(12))

    # 设置过期时间（默认5分钟）
    expire_minutes = data.get("expire_minutes", 5)
    expire_time = datetime.now() + timedelta(minutes=expire_minutes)

    # 存储密钥
    temp_keys[key] = {
        "expire_time": expire_time.timestamp(),
        "used": False,
        "user_id": user_id,
        "created_at": time.time()
    }

    print(f"[API] 生成密钥 - 用户:{user_id}, 密钥:{key}, 有效期:{expire_minutes}分钟")

    return jsonify({
        "code": 200,
        "message": "密钥生成成功",
        "key": key,
        "expire_time": int(expire_time.timestamp()),
        "expire_minutes": expire_minutes
    })


@app.route("/unlock_with_key", methods=["POST"])
def unlock_with_key():
    """
    接口4: 使用密钥开锁（一次性）

    请求示例:
    POST /unlock_with_key
    {
        "key": "ABC123DEF456"
    }
    """
    data = request.get_json() or {}
    key = data.get("key")

    if not key:
        return jsonify({
            "code": 400,
            "message": "缺少key参数"
        }), 400

    # 验证密钥
    if key not in temp_keys:
        return jsonify({
            "code": 401,
            "message": "密钥无效"
        }), 401

    key_info = temp_keys[key]

    # 检查是否已使用
    if key_info["used"]:
        return jsonify({
            "code": 403,
            "message": "密钥已使用"
        }), 403

    # 检查是否过期
    if time.time() > key_info["expire_time"]:
        del temp_keys[key]
        return jsonify({
            "code": 403,
            "message": "密钥已过期"
        }), 403

    # 验证通过，发送开锁指令
    user_id = key_info.get("user_id", "临时用户")
    print(f"[API] 密钥开锁 - 用户:{user_id}, 密钥:{key}")

    if send_mqtt_command("unlock", f"临时密钥({user_id})"):
        # 标记密钥已使用（一次性密钥）
        temp_keys[key]["used"] = True
        return jsonify({
            "code": 200,
            "message": "开锁成功",
            "timestamp": int(time.time())
        })
    else:
        return jsonify({
            "code": 500,
            "message": "MQTT发送失败"
        }), 500


@app.route("/status", methods=["GET"])
def status():
    """查询服务状态"""
    # 清理过期密钥
    current_time = time.time()
    expired_keys = [k for k, v in temp_keys.items() if v["expire_time"] < current_time]
    for k in expired_keys:
        del temp_keys[k]

    return jsonify({
        "code": 200,
        "status": "running",
        "active_keys": len([k for k, v in temp_keys.items() if not v["used"]]),
        "mqtt_broker": MQTT_BROKER
    })


if __name__ == "__main__":
    print("=" * 50)
    print("    智能门锁云端API服务器")
    print("=" * 50)
    print(f"MQTT Broker: {MQTT_BROKER}:{MQTT_PORT}")
    print(f"MQTT User: {MQTT_USER}")
    print("=" * 50)

    # 生产环境建议使用gunicorn或uwsgi
    app.run(
        host="0.0.0.0",  # 允许外部访问
        port=8000,
        debug=True
    )
