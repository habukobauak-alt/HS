#!/usr/bin/env python3
"""
终端交互工具 —— 用键盘输入模拟语音交互，方便调试

用法:
  rosrun campus_robot terminal_chat.py

支持命令:
  直接输入文字  → 发送到 /voice_command（由 RobotBrain 处理）
  /wake         → 发送唤醒指令
  /face <name>  → 模拟人脸识别结果
  /state        → 查看机器人当前状态
  /quit         → 退出
"""

import rospy
import threading
import time
from std_msgs.msg import String, Bool


class TerminalChat:
    def __init__(self):
        rospy.init_node("terminal_chat", anonymous=True)

        self.voice_cmd_pub = rospy.Publisher("/voice_command", String, queue_size=10)
        self.wake_pub = rospy.Publisher("/voiceWakeup", String, queue_size=10)
        self.face_det_pub = rospy.Publisher("/face_detected", Bool, queue_size=10)
        self.face_label_pub = rospy.Publisher("/face_label", String, queue_size=10)

        self.running = True
        self.face_active = False
        self._last_tts = ""  # 防重复打印

        # 订阅状态
        self.last_state = "idle"
        rospy.Subscriber("/robot_state", String, self._on_state)

        # 订阅 TTS 输出（打印出来）
        rospy.Subscriber("/voiceWords", String, self._on_tts)

        self._print_help()
        self._input_loop()

    def _on_state(self, msg):
        if msg.data != self.last_state:
            self.last_state = msg.data
            icons = {"idle": "💤", "waking": "⏰", "listening": "👂",
                     "thinking": "🤔", "speaking": "🔊"}
            icon = icons.get(msg.data, "❓")
            print(f"\n  [{icon} 状态: {msg.data}]\n")

    def _on_tts(self, msg):
        text = msg.data.strip()
        if len(text) > 100:
            text = text[:100] + "..."
        # 防重复：LLM 回复和 brain 的 TTS 都走 /voiceWords，会触发两次
        if text == self._last_tts:
            return
        self._last_tts = text
        if len(text) > 5:
            print(f"\n🤖 机器人: {text}\n")

    def _print_help(self):
        print("""
╔══════════════════════════════════════════╗
║     校园智能服务机器人 - 终端调试工具    ║
╠══════════════════════════════════════════╣
║  命令:                                   ║
║    /wake      唤醒机器人                  ║
║    /face XuDongchuan  模拟人脸识别       ║
║    /face off   关闭人脸模拟              ║
║    /state      查看当前状态              ║
║    /help       显示此帮助                ║
║    /quit       退出                      ║
║                                          ║
║  直接输入文字 = 语音指令                  ║
║  例如: 今天有什么课 / 打卡 / 查成绩      ║
╚══════════════════════════════════════════╝
""")

    def _input_loop(self):
        while self.running and not rospy.is_shutdown():
            try:
                user_input = input("💬 > ").strip()
            except (EOFError, KeyboardInterrupt):
                break

            if not user_input:
                continue

            if user_input.startswith("/"):
                self._handle_command(user_input)
            else:
                # 模拟语音输入
                if not self.face_active:
                    print("  ⚠️ 提示: 先用 /face <name> 模拟人脸识别")
                print(f"  📤 发送: {user_input}")
                self.voice_cmd_pub.publish(user_input)

        self.running = False

    def _handle_command(self, cmd):
        parts = cmd.split(maxsplit=1)
        action = parts[0].lower()

        if action == "/quit":
            self.running = False
            print("👋 再见！")

        elif action == "/wake":
            print("  📤 发送唤醒指令...")
            self.wake_pub.publish("start")

        elif action == "/face":
            if len(parts) < 2:
                print("  用法: /face <name>  或  /face off")
            elif parts[1] == "off":
                self.face_active = False
                self.face_det_pub.publish(False)
                print("  📤 人脸关闭")
            else:
                name = parts[1]
                self.face_active = True
                self.face_det_pub.publish(True)
                time.sleep(0.1)
                self.face_label_pub.publish(name)
                print(f"  📤 模拟人脸: {name}")

        elif action == "/state":
            print(f"  当前状态: {self.last_state}")
            print(f"  人脸模拟: {'开启' if self.face_active else '关闭'}")

        elif action == "/help":
            self._print_help()

        else:
            print(f"  未知命令: {action}")


if __name__ == "__main__":
    try:
        TerminalChat()
    except rospy.ROSInterruptException:
        pass