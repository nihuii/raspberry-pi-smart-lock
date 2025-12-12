太好了 — 我会把整个流程拆成 **最容易跟着做的 12 个小步骤**（每一步都包含你可以直接复制粘贴的命令与代码片段），从注册 EMQX Cloud 到在树莓派运行客户端、在云端部署转发 API、再到用微信开发者工具运行小程序并测试开锁。你是新手也没关系，我把所有细节写清楚了——遇到报错时我也会给排查方法。

> 在开始前，请准备：
>
> * 一台已联网的 **树莓派 4B**（已装好 Raspberry Pi OS，能通过 SSH 或直接接屏键盘操作）
> * 一台电脑安装好 **微信开发者工具**（用于运行小程序）
> * 一个 EMQX Cloud 帐号（免费即可）
> * 一个可以部署云端 API 的主机或 VPS（可选：你也可以先在本地 PC 做测试）

---

# 概览（你将完成的事情）

1. 在 **EMQX Cloud** 创建一个 broker、用户名/密码、配置 Topic/ACL。
2. 在 **树莓派** 上安装 Python、依赖，部署并运行 MQTT 客户端脚本（连接 EMQX，监听指令并控制 GPIO 开锁）。
3. 在 **云端服务器** 部署一个小 API（Flask），接收小程序请求并通过 EMQX 发布 MQTT 指令。
4. 在 **微信小程序** 用微信开发者工具导入项目，发请求给云端 API，完成远程开锁与生成/使用限时密钥。
5. 配置 systemd 让树莓派程序随系统启动并保证稳定运行。
6. 测试与排障指导。

---

# 第 0 步 — 替换占位符（先看一下）

接下来你会看到很多代码，里面有几个占位符，请按你实际情况替换：

* `EMQX_HOST` / `your-broker.emqxsl.com` —— 从 EMQX Cloud 控制台得到的 Broker 域名
* `EMQX_PORT` —— 一般用 8883（MQTT over TLS）或 1883（不安全，仅测试）
* `EMQX_USER` / `EMQX_PASS` —— 在 EMQX 控制台创建的用户名和密码
* `CLOUD_API_URL` —— 你部署云端 API 后的 HTTPS 地址（例如 `https://example.com:8000`）
* `LOCK_PIN` —— 树莓派连接继电器/电机的 GPIO 引脚（示例用 18）

---

# 第 1 步：注册与配置 EMQX Cloud（在线操作，5–15 分钟）

1. 在浏览器打开 [https://cloud.emqx.com，注册并登录（选择免费/Trial）](https://cloud.emqx.com，注册并登录（选择免费/Trial）)
2. 新建一个 **Deployment / Instance**（选择你最近的 region）
3. 在部署详情里你会看到 Broker 地址，例如 `xxxxxx.emqxsl.com`，记下它和端口（TLS 通常是 8883）
4. 在左侧菜单找到 **Authentication / Users**（或类似），创建一个用户用于树莓派与云端 API：

   * username: `pi_lock`（或任意）
   * password: `你设的强密码`
5. 在 **ACL**（访问控制）中添加规则，保证该用户可以：

   * 订阅（SUB）`door/lock/cmd`
   * 发布（PUB）`door/lock/status`
   * 规则示例（伪语法）：`ALLOW pi_lock SUB door/lock/cmd`，`ALLOW pi_lock PUB door/lock/status`
6. 确认 Broker 支持 TLS 并已开启（推荐使用 TLS）。记下 Broker 域名、端口、用户名、密码 —— 稍后会用到。

> 如果 EMQX 控制台 UI 有不同命名，找 Authentication / Users / ACL / Broker Endpoint 就能找到。

---

# 第 2 步：在树莓派上准备环境（SSH 或直接操作）

在你的电脑打开终端（或用 PuTTY SSH 到 RPi），然后执行下面命令：

```bash
# 更新系统
sudo apt update && sudo apt upgrade -y

# 安装 Python3 和 pip（通常系统已装）
sudo apt install -y python3 python3-pip

# 安装GPIO与MQTT客户端
sudo pip3 install paho-mqtt RPi.GPIO
```

如果你使用 Raspberry Pi OS Lite（无 GUI），同样适用。

---

# 第 3 步：把开锁脚本放到树莓派（可直接复制）

在树莓派上新建一个文件 `~/mqtt_pi.py`，把下面内容全部粘贴进去并保存（用 `nano ~/mqtt_pi.py`）：

```python
# mqtt_pi.py
import ssl
import time
import json
import RPi.GPIO as GPIO
import paho.mqtt.client as mqtt

# --------- 请替换下面的 EMQX 信息 ----------
MQTT_HOST = "your-broker.emqxsl.com"   # 从 EMQX 控制台得到
MQTT_PORT = 8883                       # 推荐使用 8883（TLS）
MQTT_USER = "pi_lock"
MQTT_PASS = "your_password"
# -------------------------------------------

CMD_TOPIC = "door/lock/cmd"
STATUS_TOPIC = "door/lock/status"

LOCK_PIN = 18  # 按需替换为你实际连接的 GPIO 引脚

GPIO.setmode(GPIO.BCM)
GPIO.setup(LOCK_PIN, GPIO.OUT)
GPIO.output(LOCK_PIN, GPIO.LOW)

def unlock():
    print("Unlocking...")
    GPIO.output(LOCK_PIN, GPIO.HIGH)
    time.sleep(1)          # 按你的继电器需要调整时间
    GPIO.output(LOCK_PIN, GPIO.LOW)
    print("Door unlocked")

def on_connect(client, userdata, flags, rc):
    print("Connected with result code", rc)
    client.subscribe(CMD_TOPIC)
    print("Subscribed to", CMD_TOPIC)

def on_message(client, userdata, msg):
    try:
        payload = msg.payload.decode()
        print("Message received:", payload)
        data = json.loads(payload)
    except Exception as e:
        print("Payload parse error:", e)
        return

    if data.get("cmd") == "unlock":
        unlock()
        # 回传状态
        client.publish(STATUS_TOPIC, json.dumps({"status": "unlocked", "time": int(time.time())}), qos=1)

def main():
    client_id = "raspi-" + str(int(time.time()))
    client = mqtt.Client(client_id=client_id)
    client.username_pw_set(MQTT_USER, MQTT_PASS)
    # 使用系统 CA 验证 TLS 证书
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED)
    client.on_connect = on_connect
    client.on_message = on_message

    print("Connecting to broker:", MQTT_HOST, MQTT_PORT)
    client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
    client.loop_forever()

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        GPIO.cleanup()
        print("Exiting")
```

保存并退出（在 nano 中按 `Ctrl+O` 保存，`Ctrl+X` 退出）。

---

# 第 4 步：在树莓派上测试 MQTT 客户端（先手动运行）

在树莓派终端运行：

```bash
python3 ~/mqtt_pi.py
```

观察输出：

* 应显示 `Connecting to broker: ...`
* 如果成功连接，会出现 `Connected with result code 0`（0 表示 OK）
* 程序会订阅 `door/lock/cmd`

如果报错：

* `Connection Refused`：检查 EMQX 主机地址/端口/用户密码是否正确，或是否需要白名单允许 IP
* TLS 证书错误：临时可以把 `client.tls_set()` 注释掉（不安全，仅用于本地测试），或确保系统 CA 文件存在

测试发一条 MQTT 指令（你可以在树莓派本机用 `mosquitto_pub` 安装后发，或后面我们用云端 API 去发）。如果你想本地测试安装 `mosquitto-clients`：

```bash
sudo apt install -y mosquitto-clients
mosquitto_pub -h cea17557.ala.cn-hangzhou.emqxsl.cn -p 8883 -u admin -P "123456" -t door/lock/cmd -m '{"cmd":"unlock"}' --capath /etc/ssl/certs
```

这条命令会触发 `unlock()`，继电器动作（听继电器“咔哒”声或观察门锁）。

---

# 第 5 步：设置树莓派服务随开机启动（systemd）

创建 systemd 服务：

```bash
sudo nano /etc/systemd/system/iotlock.service
```

把下面内容粘进去（调整 `ExecStart` 为你的脚本路径）：

```
[Unit]
Description=EMQX IoT Lock Service
After=network.target

[Service]
User=pi
WorkingDirectory=/home/pi
ExecStart=/usr/bin/python3 /home/pi/mqtt_pi.py
Restart=always
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
```

保存并启用：

```bash
sudo systemctl daemon-reload
sudo systemctl enable iotlock
sudo systemctl start iotlock
sudo journalctl -u iotlock -f
```

`journalctl` 会显示实时日志，方便调试。

---

# 第 6 步：部署云端 API（把小程序的请求转成 MQTT 指令）

你可以在任何可以运行 Python 的服务器（VPS / 云主机 / 本地）上部署。下面以非常简单的 Flask 应用为例（适合初学者快速上手）。

在服务器上执行：

```bash
# 创建目录
mkdir ~/iot_cloud && cd ~/iot_cloud

# 建议用虚拟环境
python3 -m venv venv
source venv/bin/activate

pip install flask flask_cors paho-mqtt
```

创建 `cloud_api.py`，内容如下（复制粘贴并替换 EMQX 信息）：

```python
# cloud_api.py
from flask import Flask, request, jsonify
from flask_cors import CORS
import json
import paho.mqtt.publish as publish
import uuid, time

# ---------- 替换为你的 EMQX 信息 ----------
BROKER = "your-broker.emqxsl.com"
PORT = 8883
USERNAME = "pi_lock"
PASSWORD = "your_password"
CMD_TOPIC = "door/lock/cmd"
# ----------------------------------------

app = Flask(__name__)
CORS(app)

share_keys = {}  # 存放限时密钥

@app.post("/unlock")
def unlock():
    # 可在此校验用户 token 等（简单版略）
    publish.single(
        CMD_TOPIC,
        json.dumps({"cmd": "unlock"}),
        hostname=BROKER,
        port=PORT,
        auth={'username': USERNAME, 'password': PASSWORD},
        tls={"cert_reqs": 2}
    )
    return jsonify(ok=True, msg="unlock command sent")

@app.post("/genkey")
def genkey():
    key = str(uuid.uuid4())[:8]
    expire_seconds = 5 * 60
    share_keys[key] = time.time() + expire_seconds
    return jsonify(key=key, expire=expire_seconds)

@app.post("/unlock_with_key")
def unlock_with_key():
    data = request.json or {}
    k = data.get("key")
    if not k or k not in share_keys:
        return jsonify(ok=False, msg="invalid key")
    if time.time() > share_keys[k]:
        return jsonify(ok=False, msg="expired")
    # 使用密钥触发一次开锁，并删除（一次性）
    publish.single(
        CMD_TOPIC,
        json.dumps({"cmd": "unlock"}),
        hostname=BROKER,
        port=PORT,
        auth={'username': USERNAME, 'password': PASSWORD},
        tls={"cert_reqs": 2}
    )
    del share_keys[k]
    return jsonify(ok=True, msg="unlocked using key")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)
```

运行测试（临时）：

```bash
source venv/bin/activate
python cloud_api.py
```

使用 `curl` 测试发送开锁指令（在本地或你的电脑）：

```bash
curl -X POST http://your_server_ip:8000/unlock
```

如果一切正常，树莓派会接收并开锁。

> 生产建议：使用 HTTPS、添加用户认证（JWT）、限制频率（rate-limit）并把该服务部署到 gunicorn + nginx 或使用云函数。

---

# 第 7 步：微信小程序代码（最简单可运行版）

在电脑上打开微信开发者工具，新建项目（不选择云开发），把下面文件结构放进去（我把关键文件给出）：

项目结构：

```
minilock/
  app.json
  app.js
  app.wxss
  pages/login/login.wxml
  pages/login/login.js
  pages/home/home.wxml
  pages/home/home.js
  pages/sharekey/sharekey.wxml
  pages/sharekey/sharekey.js
```

### app.json

```json
{
  "pages": [
    "pages/login/login",
    "pages/home/home",
    "pages/sharekey/sharekey"
  ],
  "window": {
    "navigationBarTitleText": "智能门锁",
    "navigationBarBackgroundColor": "#2B7FFF",
    "backgroundColor": "#F7F8FA"
  }
}
```

### pages/home/home.wxml

```xml
<view class="container">
  <view class="title">智能门锁</view>
  <button bindtap="unlock">远程开锁</button>
  <button bindtap="genKey">生成限时密钥</button>
</view>
```

### pages/home/home.js

```javascript
Page({
  unlock() {
    wx.request({
      url: "https://your_server_domain:8000/unlock", // 替换为 cloud_api 的地址
      method: "POST",
      success: () => {
        wx.showToast({ title: "开锁指令已发送", icon: "success" })
      },
      fail: () => {
        wx.showToast({ title: "请求失败", icon: "none" })
      }
    })
  },

  genKey() {
    wx.request({
      url: "https://your_server_domain:8000/genkey",
      method: "POST",
      success: (res) => {
        wx.showModal({
          title: '限时密钥',
          content: `密钥：${res.data.key}\n有效期（秒）：${res.data.expire}`
        })
      }
    })
  }
})
```

> 在开发者工具运行时，如果你使用的是 HTTP（非 HTTPS），需要在“详情”里打开允许不安全请求，**但生产必须使用 HTTPS**。

---

# 第 8 步：端到端测试流程（建议按次序执行）

1. 启动树莓派服务：`sudo systemctl start iotlock`（或 `python3 mqtt_pi.py`）
2. 启动云端 API：`python cloud_api.py`（或你的部署方式）
3. 在微信开发者工具点击「远程开锁」按钮 → 云端 API 返回成功 → 树莓派收到 MQTT 并执行 `unlock()`
4. 在树莓派的 `journalctl -u iotlock -f` 中查看接收日志，或直接看控制台输出
5. 生成限时密钥：点击「生成限时密钥」，把密钥分享给朋友 → 朋友使用 `POST /unlock_with_key {key: "xxx"}` 就能开锁（你也可以把这个接口接入另一个小程序页面）

---

# 第 9 步：安全建议（务必注意）

1. **生产环境必须启用 TLS（EMQX 的 8883），并使用 HTTPS 访问云端 API。**
2. 在云端 API 增加用户认证（例如 JWT、微信登录凭证或账号密码）避免被滥用。
3. 限时密钥采用一次性且短期（例如 5 分钟），并在使用后立即删除。
4. 对云端接口做 rate-limiting（防止暴力开锁尝试）。
5. 在 EMQX 中只允许特定用户订阅/发布指定 topic（ACL）。
6. 日志中避免写明明文密码或密钥。

---

# 第 10 步：常见问题与排查

* **树莓派连接不上 Broker**：

  * 检查 DNS 是否能解析 `your-broker.emqxsl.com`：`ping your-broker.emqxsl.com`
  * 检查端口是否被防火墙阻止（公司网络/家庭路由可能拦截 8883）
  * 临时用 1883（非 TLS）测试，看是否能连上（注意安全风险）
  * 检查用户名/密码是否与 EMQX 控制台一致

* **cloud_api 发布 MQTT 失败**：

  * 在服务器上尝试用 `mosquitto_pub` 手动发布测试（参考上文命令）
  * 查看云端错误日志（Flask 控制台）以确认具体异常

* **小程序请求失败**：

  * 在开发者工具里看 Network → 请求是否到达你的 cloud_api
  * 确认 cloud_api 地址使用 HTTPS（或允许 HTTP 在调试中）

* **继电器没动作**：

  * 检查 GPIO 引脚是否正确，继电器模块是否接对（外接电源、GND 等）
  * 单独写个 Python 测试脚本切换该 GPIO 看能否触发继电器

---

# 第 11 步：后续改进（如果你愿意我可以直接帮你做）

* 用 **微信登录** + 云端 JWT 验证用户（提高安全）
* 把 cloud_api 部署为 **HTTPS（Let's Encrypt + nginx）** 并用 gunicorn 运行
* 在小程序中显示设备在线状态（订阅 `door/lock/status` 并在云端转发）
* 增加摄像头抓图并把图片保存到 OSS（阿里云对象存储），小程序查看抓拍图
* 扩展多设备支持（为每台门锁分不同 topic）

---

# 第 12 步：现在你可以复制的最重要命令清单（速查）

在树莓派：

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip mosquitto-clients
sudo pip3 install paho-mqtt RPi.GPIO
nano ~/mqtt_pi.py    # 粘贴脚本
python3 ~/mqtt_pi.py  # 本地运行测试
```

在云端服务器：

```bash
mkdir ~/iot_cloud && cd ~/iot_cloud
python3 -m venv venv
source venv/bin/activate
pip install flask flask_cors paho-mqtt
nano cloud_api.py    # 粘贴脚本
python cloud_api.py
```

微信小程序：用微信开发者工具新建项目、粘贴上面 `pages/home/*` 的代码并运行。

---

如果你现在想，我可以立刻（在本条回复内）为你做其中任意一项的**具体填空与文件生成**，比如：

* 把 `mqtt_pi.py` 的 EMQX 信息和 GPIO 引脚用你提供的值替换后给你一个完整文件；
* 生成一个可直接导入微信开发者工具的 **ZIP 包**（把所有小程序文件放好）；
* 帮你写一个更健壮的 `cloud_api.py`（加入微信登录或简单的 token 校验）。

告诉我你第一步想要我帮你“把哪一部分填好并把文件内容给你”——我会直接把可复制的完整文件发给你，不会再问额外问题。
