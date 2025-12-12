#!/bin/bash
# 云端服务器依赖安装脚本

echo "========================================"
echo "  智能门锁云端API - 依赖安装"
echo "========================================"

# 检测操作系统
if [ -f /etc/os-release ]; then
    . /etc/os-release
    OS=$ID
else
    echo "无法检测操作系统类型"
    exit 1
fi

# 安装Python3和pip
echo ""
echo "[1/3] 安装Python环境..."
if [ "$OS" = "ubuntu" ] || [ "$OS" = "debian" ]; then
    sudo apt update
    sudo apt install -y python3 python3-pip
elif [ "$OS" = "centos" ] || [ "$OS" = "rhel" ]; then
    sudo yum install -y python3 python3-pip
else
    echo "请手动安装Python 3.7+"
fi

# 安装Python依赖
echo ""
echo "[2/3] 安装Python依赖包..."
pip3 install -r requirements.txt

# 安装生产环境依赖（可选）
echo ""
read -p "是否安装生产环境依赖 (Gunicorn)? [y/N]: " install_prod
if [ "$install_prod" = "y" ] || [ "$install_prod" = "Y" ]; then
    echo "[3/3] 安装Gunicorn..."
    pip3 install gunicorn
else
    echo "[3/3] 跳过生产环境依赖"
fi

echo ""
echo "========================================"
echo "  安装完成！"
echo "========================================"
echo ""
echo "下一步："
echo "1. 编辑 app.py 配置EMQX连接信息"
echo "2. 运行 python3 app.py 测试"
echo "3. 配置防火墙：sudo ufw allow 8000"
echo "4. 生产环境使用 gunicorn -w 4 -b 0.0.0.0:8000 app:app"
echo ""
