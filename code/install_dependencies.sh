#!/bin/bash
# 树莓派端依赖安装脚本

echo "========================================"
echo "  树莓派智能门锁系统 - 依赖安装"
echo "========================================"

# 更新软件源
echo ""
echo "[1/5] 更新软件源..."
sudo apt update

# 安装系统依赖
echo ""
echo "[2/5] 安装系统依赖..."
sudo apt install -y python3-pip python3-rpi.gpio

# 安装MQTT客户端库
echo ""
echo "[3/5] 安装MQTT库..."
pip3 install paho-mqtt

# 安装人脸识别库（可选，如果需要人脸识别功能）
read -p "是否安装人脸识别库？(需要较长时间) [y/N]: " install_face
if [ "$install_face" = "y" ] || [ "$install_face" = "Y" ]; then
    echo ""
    echo "[4/5] 安装人脸识别库..."
    sudo apt install -y cmake libopenblas-dev liblapack-dev libjpeg-dev
    pip3 install face-recognition opencv-python
else
    echo "[4/5] 跳过人脸识别库安装"
fi

# 安装其他必要库
echo ""
echo "[5/5] 安装其他依赖..."
pip3 install picamera  # 如果使用树莓派摄像头模块

echo ""
echo "========================================"
echo "  安装完成！"
echo "========================================"
echo ""
echo "下一步："
echo "1. 编辑 mqtt_config.py 配置EMQX连接信息"
echo "2. 运行 python3 main_mqtt.py 测试"
echo "3. 配置systemd服务实现开机自启"
echo ""
