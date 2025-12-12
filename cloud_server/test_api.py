#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
云端API测试脚本
用于验证Flask API服务是否正常工作
"""

import requests
import json
import sys
import time

# 配置服务器地址
API_BASE_URL = "http://localhost:8000"  # 如果在其他机器测试，修改为服务器IP

def print_header(text):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"   {text}")
    print("=" * 60)

def test_server_status():
    """测试1：服务器状态"""
    print("\n📡 测试1: 检查服务器状态...")
    try:
        response = requests.get(f"{API_BASE_URL}/", timeout=5)
        if response.status_code == 200:
            print("✅ 服务器运行正常")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 服务器响应异常: {response.status_code}")
            return False
    except requests.exceptions.ConnectionError:
        print(f"❌ 无法连接到服务器: {API_BASE_URL}")
        print("   请确认：")
        print("   1. 服务器是否正在运行 (python3 app.py)")
        print("   2. 防火墙是否开放8000端口")
        print("   3. API_BASE_URL是否配置正确")
        return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_unlock():
    """测试2：开锁接口"""
    print("\n🔓 测试2: 测试开锁接口...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/unlock",
            json={"user_id": "test_user", "source": "测试脚本"},
            timeout=5
        )
        if response.status_code == 200:
            print("✅ 开锁指令发送成功")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 开锁失败: {response.status_code}")
            print(f"   响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_lock():
    """测试3：关锁接口"""
    print("\n🔒 测试3: 测试关锁接口...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/lock",
            json={"user_id": "test_user", "source": "测试脚本"},
            timeout=5
        )
        if response.status_code == 200:
            print("✅ 关锁指令发送成功")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 关锁失败: {response.status_code}")
            print(f"   响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_genkey():
    """测试4：生成临时密钥"""
    print("\n🔑 测试4: 测试生成临时密钥...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/genkey",
            json={"user_id": "test_user", "expire_minutes": 5},
            timeout=5
        )
        if response.status_code == 200:
            data = response.json()
            print("✅ 临时密钥生成成功")
            print(f"   密钥: {data.get('key')}")
            print(f"   有效期: {data.get('expire_minutes')} 分钟")
            return data.get('key')
        else:
            print(f"❌ 密钥生成失败: {response.status_code}")
            print(f"   响应: {response.text}")
            return None
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return None

def test_unlock_with_key(key):
    """测试5：使用密钥开锁"""
    print("\n🔐 测试5: 测试使用密钥开锁...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/unlock_with_key",
            json={"key": key},
            timeout=5
        )
        if response.status_code == 200:
            print("✅ 使用密钥开锁成功")
            print(f"   响应: {response.json()}")
            return True
        else:
            print(f"❌ 使用密钥开锁失败: {response.status_code}")
            print(f"   响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_duplicate_key(key):
    """测试6：重复使用密钥（应该失败）"""
    print("\n🔁 测试6: 测试重复使用密钥（应该失败）...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/unlock_with_key",
            json={"key": key},
            timeout=5
        )
        if response.status_code == 403:
            print("✅ 正确拒绝了重复使用的密钥")
            print(f"   响应: {response.json()}")
            return True
        elif response.status_code == 200:
            print("❌ 错误：允许了重复使用密钥（安全问题！）")
            return False
        else:
            print(f"⚠️  意外的响应: {response.status_code}")
            print(f"   响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def test_invalid_key():
    """测试7：使用无效密钥（应该失败）"""
    print("\n❓ 测试7: 测试无效密钥（应该失败）...")
    try:
        response = requests.post(
            f"{API_BASE_URL}/unlock_with_key",
            json={"key": "INVALID_KEY_123"},
            timeout=5
        )
        if response.status_code == 401:
            print("✅ 正确拒绝了无效密钥")
            print(f"   响应: {response.json()}")
            return True
        elif response.status_code == 200:
            print("❌ 错误：接受了无效密钥（安全问题！）")
            return False
        else:
            print(f"⚠️  意外的响应: {response.status_code}")
            print(f"   响应: {response.text}")
            return False
    except Exception as e:
        print(f"❌ 请求异常: {e}")
        return False

def run_all_tests():
    """运行所有测试"""
    print_header("云端API测试")
    print(f"\n📋 配置信息：")
    print(f"   API地址: {API_BASE_URL}")
    print(f"\n🔄 开始测试...\n")

    results = []

    # 测试1：服务器状态
    results.append(("服务器状态", test_server_status()))
    if not results[-1][1]:
        print("\n⚠️  服务器无法访问，终止测试")
        return results

    time.sleep(1)

    # 测试2：开锁接口
    results.append(("开锁接口", test_unlock()))
    time.sleep(1)

    # 测试3：关锁接口
    results.append(("关锁接口", test_lock()))
    time.sleep(1)

    # 测试4：生成临时密钥
    temp_key = test_genkey()
    results.append(("生成临时密钥", temp_key is not None))
    time.sleep(1)

    if temp_key:
        # 测试5：使用密钥开锁
        results.append(("使用密钥开锁", test_unlock_with_key(temp_key)))
        time.sleep(1)

        # 测试6：重复使用密钥
        results.append(("拒绝重复密钥", test_duplicate_key(temp_key)))
        time.sleep(1)

    # 测试7：无效密钥
    results.append(("拒绝无效密钥", test_invalid_key()))

    # 显示测试结果
    print_header("测试结果汇总")

    passed = 0
    failed = 0
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{status} - {test_name}")
        if result:
            passed += 1
        else:
            failed += 1

    print(f"\n总计: {passed} 通过, {failed} 失败")

    if failed == 0:
        print("\n🎉 恭喜！所有测试通过，云端API工作正常！")
        print("\n下一步：")
        print("1. 配置微信小程序的 apiBaseUrl")
        print("2. 测试小程序远程控制功能")
        print("3. 配置systemd服务实现开机自启")
        return True
    else:
        print("\n⚠️  部分测试失败，请检查配置")
        print("\n常见问题：")
        print("1. MQTT发送失败 → 检查app.py中的MQTT配置")
        print("2. 密钥功能异常 → 检查服务器日志")
        return False

if __name__ == "__main__":
    print("\n提示：请确保云端API服务正在运行")
    print("如果服务器不在本机，请修改脚本中的 API_BASE_URL\n")

    input("按回车键开始测试...")

    success = run_all_tests()
    sys.exit(0 if success else 1)
