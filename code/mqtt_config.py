# MQTT配置文件 - 请根据你的EMQX Cloud设置修改以下参数

# ============== EMQX Cloud 连接配置 ==============
# 在EMQX Cloud控制台 -> 部署详情 中获取以下信息

MQTT_BROKER = "xxxxxxxx.ala.cn-hangzhou.emqxsl.cn"  # 替换为你的EMQX Cloud连接地址
MQTT_PORT = 8883                                      # TLS加密端口（推荐）
# MQTT_PORT = 1883                                    # 非加密端口（仅测试用）

# 在EMQX Cloud控制台 -> 认证 -> 用户管理 中创建
MQTT_USER = "admin"           # 替换为你创建的用户名
MQTT_PASSWORD = "123456" # 替换为你创建的密码

# ============== MQTT Topic 定义 ==============
TOPIC_CMD = "door/lock/cmd"        # 订阅：接收开锁/关锁指令
TOPIC_STATUS = "door/lock/status"  # 发布：上报门锁状态

# ============== TLS/SSL 配置 ==============
USE_TLS = True  # 使用TLS加密连接（推荐）

# ============== 客户端标识 ==============
CLIENT_ID = "raspberry_pi_lock"  # MQTT客户端ID
