# 💻 软件部署与配置指南

本指南整合了环境安装、参数配置、云端部署及微信小程序对接的完整流程。请按顺序执行。

---

## 第一阶段：环境与依赖安装

### 1. 树莓派端 (Raspberry Pi)

**步骤 1.1：开启硬件接口**
在终端输入 `sudo raspi-config`，进入 `Interface Options`：
- 开启 **Camera** (如使用 CSI 摄像头)
- 开启 **I2C** (必须开启，用于 NFC 模块)
- 开启 **SSH** (方便远程调试)
完成后重启树莓派。

**步骤 1.2：安装系统库**
```bash
sudo apt update
sudo apt install -y python3-pip python3-rpi.gpio cmake libopenblas-dev libjpeg-dev i2c-tools
```

**步骤 1.3：安装 Python 依赖库**

Bash

```
# MQTT 通信库
pip3 install paho-mqtt

# NFC 驱动库 (用于 PN532)
pip3 install adafruit-circuitpython-pn532

# 人脸识别库 (耗时较长，请耐心等待)
pip3 install face-recognition opencv-python
```

### 2. 云端服务器 (Cloud Server)

步骤 2.1：准备环境

确保服务器安装了 Python 3.7+。

Bash

```
# 上传 cloud_server 文件夹后进入目录
cd cloud_server
pip3 install -r requirements.txt
# (主要包含 flask, flask-cors, paho-mqtt)
```

------

## 第二阶段：关键配置修改 (必做!)

系统正常运行依赖于 **树莓派**、**云端服务器** 和 **微信小程序** 三端的配置一致。

### 1. 获取 EMQX Cloud 连接信息

1. 登录 [EMQX Cloud](https://cloud.emqx.com/) 创建免费部署。
2. 记录 **连接地址** (例如 `xxx.ala.cn-hangzhou.emqxsl.cn`)。
3. 在"认证鉴权"中创建用户，记录 **用户名** 和 **密码**。

### 2. 修改树莓派配置 (`code/mqtt_config.py`)

Python

```
MQTT_BROKER = "你的EMQX连接地址"
MQTT_PORT = 8883            # 务必使用 TLS 端口
MQTT_USER = "admin"         # 你的 MQTT 用户名
MQTT_PASSWORD = "123456"    # 你的 MQTT 密码
```

### 3. 修改云端服务器配置 (`cloud_server/app.py`)

找到第 12-15 行，填入与上面**完全一致**的信息：

Python

```
MQTT_BROKER = "你的EMQX连接地址"
MQTT_PORT = 8883
MQTT_USER = "admin"
MQTT_PASSWORD = "123456"
```

### 4. 修改微信小程序配置 (`wechat_miniprogram/app.js`)

获取你的云端服务器公网 IP，修改 API 地址：

JavaScript

```
globalData: {
  // 注意：本地调试可用 http，正式上线需 https
  apiBaseUrl: 'http://你的服务器IP:8000', 
  userId: 'admin'
}
```

------

## 第三阶段：运行与测试

### 1. 启动云端 API 服务

在服务器端：

Bash

```
cd cloud_server
# 允许外部访问
python3 app.py
```

*成功标志*：看到 `Running on http://0.0.0.0:8000`。

> **注意**：请确保服务器防火墙（安全组）已开放 **8000** 端口。

### 2. 启动树莓派主程序

在树莓派端（建议使用包含完整功能的 `_pro` 版本）：

Bash

```
cd code
python3 main_mqtt_pro.py
```

*成功标志*：

- 终端显示 `[MQTT] 已连接到EMQX Cloud`
- NFC 模块初始化成功
- 摄像头初始化成功
- 看到 `--- 系统就绪 ---`

### 3. 运行微信小程序

1. 打开微信开发者工具，导入 `wechat_miniprogram` 文件夹。
2. 在详情设置中勾选 **"不校验合法域名..."** (开发环境必须勾选)。
3. 点击编译，尝试点击"开锁"按钮。

------

## 🔧 常见问题排查 (Troubleshooting)

| **问题现象**           | **可能原因**         | **解决方案**                                                 |
| ---------------------- | -------------------- | ------------------------------------------------------------ |
| **NFC 初始化失败**     | I2C 未开启或接线错误 | 检查 `sudo raspi-config` 是否开启 I2C；检查 SDA/SCL 线序。   |
| **MQTT 连接错误码 5**  | 认证失败             | 检查 `mqtt_config.py` 中的用户名和密码是否与 EMQX 控制台一致。 |
| **小程序提示网络错误** | API 服务器无法连接   | 1. 检查云服务器防火墙是否开放 8000 端口。 2. 检查 `app.js` IP 是否正确。 3. 浏览器直接访问 `http://IP:8000` 测试。 |
| **舵机不转/乱转**      | 供电不足或共地问题   | 确保舵机接在 5V 引脚；如果使用外接电源，必须将外接电源的 GND 与树莓派 GND 连接。 |
| **人脸识别卡顿**       | 树莓派性能限制       | 这是一个正常现象。代码中已通过缩小分辨率 (`320x240`) 优化，请确保光线充足。 |