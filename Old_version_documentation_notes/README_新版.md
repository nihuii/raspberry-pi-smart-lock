# 🚪 树莓派智能门锁系统（远程控制版）

基于树莓派4B的智能门锁毕业设计项目，支持本地（键盘密码、人脸识别）和远程（微信小程序）多种开锁方式。

![系统架构](https://img.shields.io/badge/架构-MQTT分布式-blue)
![平台](https://img.shields.io/badge/平台-树莓派4B-red)
![Python](https://img.shields.io/badge/Python-3.7+-green)
![状态](https://img.shields.io/badge/状态-可部署-brightgreen)

---

## 🌟 核心特性

### 多种开锁方式
- ✅ **键盘密码开锁** - 4位数字密码
- ✅ **人脸识别开锁** - 基于face_recognition库
- ✅ **远程开锁** - 微信小程序控制
- ✅ **临时密钥** - 5分钟有效期，一次性使用

### 系统特点
- 🔒 **高安全性** - TLS加密通信、用户认证、密钥限时
- 🚀 **低延迟** - MQTT实时通信，开锁响应<1秒
- 🔌 **模块化设计** - 硬件驱动独立封装，易于扩展
- 📱 **跨平台** - 树莓派 + 云端 + 微信小程序
- 🌐 **远程监控** - 实时状态上报，操作日志记录

---

## 📦 项目组成

```
智能门锁系统
├── 树莓派端（本地控制）
│   ├── 硬件驱动（舵机、键盘、电位器、摄像头）
│   ├── MQTT客户端（订阅远程指令）
│   └── 状态上报（实时同步门锁状态）
│
├── 云端服务器（业务逻辑）
│   ├── Flask API（HTTP接口）
│   ├── MQTT发布器（发送指令）
│   └── 临时密钥管理（生成、验证、过期）
│
└── 微信小程序（用户界面）
    ├── 远程开锁/关锁
    ├── 临时密钥生成与分享
    └── 状态查询
```

---

## 🚀 快速开始

### 前置要求

#### 硬件
- 树莓派4B（已配置GPIO硬件）
- 云服务器或本地电脑（运行Flask API）

#### 软件
- Python 3.7+
- EMQX Cloud账号（免费版）
- 微信开发者工具

---

### 5分钟快速部署

#### 第一步：配置EMQX Cloud
1. 访问 https://cloud.emqx.com/ 注册并创建部署
2. 创建MQTT用户（用户名：`admin`，密码：`123456`）
3. 复制连接地址（如：`xxxx.ala.cn-hangzhou.emqxsl.cn`）

#### 第二步：树莓派端配置
```bash
# 1. 安装依赖
pip3 install paho-mqtt

# 2. 修改配置文件
nano code/mqtt_config.py
# 填入EMQX连接信息

# 3. 启动程序
python3 code/main_mqtt.py
```

#### 第三步：云端服务器配置
```bash
# 1. 安装依赖
cd cloud_server
pip3 install -r requirements.txt

# 2. 修改配置文件
nano app.py
# 填入EMQX连接信息（与树莓派相同）

# 3. 启动服务
python3 app.py
```

#### 第四步：微信小程序配置
1. 用微信开发者工具导入 `wechat_miniprogram` 文件夹
2. 修改 `app.js` 中的 `apiBaseUrl` 为云端服务器地址
3. 点击"编译"运行

**详细步骤** → 查看 [快速启动指南.md](快速启动指南.md)

---

## 📖 文档导航

| 文档 | 说明 | 适用人群 |
|------|------|---------|
| [快速启动指南.md](快速启动指南.md) | 5分钟快速部署 | 🚀 新手必读 |
| [部署指南.md](部署指南.md) | 详细部署步骤和故障排除 | 📚 完整参考 |
| [配置检查清单.md](配置检查清单.md) | 配置检查和测试清单 | ✅ 验证工具 |
| [项目文件说明.md](项目文件说明.md) | 完整文件结构和说明 | 📂 开发者 |
| [引脚连接.txt](引脚连接.txt) | GPIO硬件连接说明 | 🔌 硬件配置 |

---

## 🔧 系统架构

```
┌──────────────────┐     HTTP      ┌──────────────────┐
│  微信小程序       │  ──────────>  │  云端Flask API   │
│  (用户界面)       │  <──────────  │  (业务逻辑)      │
└──────────────────┘               └──────────────────┘
        │                                    │
        │                                    │ MQTT Publish
        │                                    ▼
        │                          ┌──────────────────┐
        │                          │   EMQX Cloud     │
        │                          │   (消息中转)     │
        │                          └──────────────────┘
        │                                    │
        │                                    │ MQTT Subscribe
        │                                    ▼
        │                          ┌──────────────────┐
        └─────────────────────────>│   树莓派4B       │
                 查询状态            │   (门锁控制)     │
                                   └──────────────────┘
```

### 通信流程

#### 远程开锁流程
```
1. 用户点击小程序"开锁"按钮
2. 小程序发送HTTP请求 → 云端API
3. 云端API发布MQTT消息 → EMQX Cloud
4. EMQX转发消息 → 树莓派
5. 树莓派控制舵机转动 → 门锁打开
6. 树莓派上报状态 → EMQX Cloud
```

#### 临时密钥流程
```
1. 用户生成临时密钥 → 云端API创建密钥（5分钟有效）
2. 用户分享密钥给访客
3. 访客输入密钥 → 云端API验证密钥
4. 验证通过 → 发送开锁指令（密钥标记为已使用）
5. 树莓派开锁
```

---

## 🛠️ 技术栈

### 树莓派端
- **语言**: Python 3.7+
- **硬件控制**: RPi.GPIO
- **MQTT客户端**: paho-mqtt
- **人脸识别**: face_recognition, OpenCV
- **舵机控制**: PWM (50Hz)

### 云端服务器
- **框架**: Flask 3.0
- **MQTT**: paho-mqtt
- **跨域**: Flask-CORS
- **部署**: Gunicorn + Nginx (生产环境)

### 微信小程序
- **框架**: 原生小程序
- **通信**: wx.request (HTTP)
- **UI**: WXSS自定义样式

### 消息中间件
- **MQTT Broker**: EMQX Cloud
- **协议版本**: MQTT 3.1.1
- **传输加密**: TLS 1.2+

---

## 📊 API接口

### 1. 直接开锁
```http
POST http://服务器IP:8000/unlock
Content-Type: application/json

{
  "user_id": "user123",
  "source": "小程序"
}
```

### 2. 直接关锁
```http
POST http://服务器IP:8000/lock
Content-Type: application/json

{
  "user_id": "user123",
  "source": "小程序"
}
```

### 3. 生成临时密钥
```http
POST http://服务器IP:8000/genkey
Content-Type: application/json

{
  "user_id": "user123",
  "expire_minutes": 5
}

响应：
{
  "code": 200,
  "key": "ABC123DEF456",
  "expire_time": 1234567890,
  "expire_minutes": 5
}
```

### 4. 使用密钥开锁
```http
POST http://服务器IP:8000/unlock_with_key
Content-Type: application/json

{
  "key": "ABC123DEF456"
}
```

---

## 🧪 测试工具

### 树莓派MQTT连接测试
```bash
cd code
python3 test_mqtt.py
```
自动测试EMQX连接、订阅、发布、接收消息

### 云端API功能测试
```bash
cd cloud_server
python3 test_api.py
```
自动测试所有API接口（开锁、关锁、密钥生成、密钥验证）

---

## 🔒 安全性

### 通信安全
- ✅ MQTT使用TLS 1.2加密（8883端口）
- ✅ 用户名密码认证
- ✅ EMQX Cloud提供ACL访问控制

### 密钥安全
- ✅ 临时密钥：12位随机字符（大写字母+数字）
- ✅ 时间限制：默认5分钟有效期
- ✅ 一次性使用：使用后立即失效

### API安全
- ⚠️ 当前HTTP（开发阶段）
- ✅ 建议生产环境：Nginx + HTTPS + Let's Encrypt

---

## 📝 开发计划

### 已完成 ✅
- [x] 本地键盘密码开锁
- [x] 人脸识别开锁
- [x] MQTT远程通信
- [x] 微信小程序远程控制
- [x] 临时密钥功能
- [x] 状态实时上报

### 未来扩展 🚧
- [ ] 数据库存储（开锁记录）
- [ ] 微信登录认证
- [ ] 多用户权限管理
- [ ] 视频监控集成
- [ ] 微信模板消息通知
- [ ] 语音控制（智能音箱）
- [ ] 访客管理系统
- [ ] 开锁日志统计分析

---

## 🎓 学习路线

### Day 1：基础部署
- 配置EMQX Cloud
- 部署树莓派本地控制
- 测试键盘和舵机

### Day 2：MQTT通信
- 理解MQTT协议
- 配置树莓派MQTT客户端
- 测试消息收发

### Day 3：云端API
- 部署Flask服务器
- 测试API接口
- 理解业务逻辑

### Day 4：小程序开发
- 配置微信开发者工具
- 测试远程开锁
- 实现临时密钥功能

### Day 5：生产部署
- 配置systemd自启动
- 启用HTTPS
- 性能优化

---

## 🤝 贡献

欢迎提交Issue和Pull Request！

### 项目规范
- Python代码遵循PEP 8
- 使用有意义的commit信息
- 添加必要的注释和文档

---

## 📄 许可证

本项目仅供学习交流使用。

---

## 📞 技术支持

### 常见问题
查看 [部署指南.md](部署指南.md) 的"常见问题"章节

### 故障排除
1. 使用测试脚本验证配置
2. 查看系统日志
3. 检查EMQX Cloud控制台

### 日志查看
```bash
# 树莓派
sudo journalctl -u smart-lock.service -f

# 云端服务器
sudo journalctl -u smart-lock-api.service -f
```

---

## 🎉 鸣谢

- EMQX Cloud - MQTT云服务
- Flask - Web框架
- face_recognition - 人脸识别库
- 树莓派社区

---

## 📸 项目演示

### 小程序界面
- 主页：开锁/关锁控制
- 临时密钥页：密钥生成与使用

### 树莓派硬件
- 4x4矩阵键盘
- SG90舵机
- B1K电位器
- USB摄像头

---

**祝你使用愉快！** 🚀

如有问题，请参考 [快速启动指南.md](快速启动指南.md) 或 [部署指南.md](部署指南.md)
