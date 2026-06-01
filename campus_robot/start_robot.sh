#!/bin/bash
# ================================================================
#  校园智能服务机器人 - 便捷启动脚本
#
#  用法:
#    ./start_robot.sh              # 完整启动（需要硬件）
#    ./start_robot.sh --sim        # 模拟模式（仅编排 + 大模型 + 终端聊天）
#    ./start_robot.sh --no-camera  # 不启动相机
#
#  关键改进：
#    iat_publish 输出 remap 到 /stt_raw，避免 tts_subscribe 回音
#    RobotBrain 统一编排所有交互
# ================================================================

set -e

MODE="full"

for arg in "$@"; do
    case $arg in
        --sim)       MODE="sim" ;;
        --no-camera) MODE="no-camera" ;;
        --help)
            echo "用法: $0 [--sim|--no-camera|--help]"
            echo "  --sim        模拟模式（编排+大模型+终端聊天）"
            echo "  --no-camera  不启动相机和人脸识别"
            echo "  --help       显示帮助"
            exit 0
            ;;
    esac
done

# 检查 roscore
echo ">>> 检查 roscore ..."
if ! rostopic list &>/dev/null 2>&1; then
    echo ">>> 启动 roscore ..."
    roscore &
    sleep 3
fi

echo ">>> 机器人系统启动中 (模式: $MODE) ..."

if [ "$MODE" = "sim" ]; then
    # 模拟模式：大模型 + 编排 + 终端聊天
    echo "  [大模型] 启动 Qwen ..."
    roslaunch rfa_gpt qwen.launch &
    sleep 2

    echo "  [编排] 启动 RobotBrain (stt_topic=/stt_raw)..."
    rosrun campus_robot robot_brain.py _stt_topic:=/stt_raw &
    sleep 1

    echo "  [终端] 启动终端聊天工具 ..."
    rosrun campus_robot terminal_chat.py

elif [ "$MODE" = "no-camera" ]; then
    # 无相机：语音 + 大模型 + 编排
    echo "  [语音] 启动 iat_publish (输出 remap 到 /stt_raw) ..."
    rosrun jupiterobot2_voice_xf iat_publish /voiceWords:=/stt_raw &
    sleep 1

    echo "  [语音] 启动 tts_subscribe ..."
    rosrun jupiterobot2_voice_xf tts_subscribe &
    sleep 1

    echo "  [大模型] 启动 Qwen ..."
    roslaunch rfa_gpt qwen.launch &
    sleep 2

    echo "  [编排] 启动 RobotBrain ..."
    rosrun campus_robot robot_brain.py _stt_topic:=/stt_raw

else
    # 完整模式
    echo "  [相机] 启动 Astra ..."
    roslaunch astra_camera astra.launch &
    sleep 3

    echo "  [视觉] 启动人脸识别 ..."
    roslaunch opencv_apps face_recognition.launch image:=/camera/color/image_raw &
    sleep 2

    echo "  [语音] 启动 iat_publish (输出 remap 到 /stt_raw) ..."
    rosrun jupiterobot2_voice_xf iat_publish /voiceWords:=/stt_raw &
    sleep 1

    echo "  [语音] 启动 tts_subscribe ..."
    rosrun jupiterobot2_voice_xf tts_subscribe &
    sleep 1

    echo "  [大模型] 启动 Qwen ..."
    roslaunch rfa_gpt qwen.launch &
    sleep 2

    echo "  [编排] 启动 RobotBrain ..."
    rosrun campus_robot robot_brain.py _stt_topic:=/stt_raw
fi

echo ">>> 机器人系统已停止"
