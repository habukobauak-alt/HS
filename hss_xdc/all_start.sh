#!/bin/bash

# 先检查 roscore 是否已运行，若未运行则启动
if ! pgrep -x "roscore" > /dev/null; then
    echo "启动 roscore ..."
    roscore &
    sleep 3   # 等待 roscore 完全启动
fi

# 启动总 launch 文件（自动管理所有节点的循环启动）
echo "启动所有节点 ..."
roslaunch jupiterobot2_voice_xf all_start.launch
# 如果上面的 roslaunch 退出（例如用户按 Ctrl+C），脚本结束