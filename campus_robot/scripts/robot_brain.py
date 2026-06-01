#!/usr/bin/env python3
"""
校园智能服务机器人 - 中央控制节点 (RobotBrain)

状态机驱动的多模态交互编排器：
  IDLE → (人脸/唤醒词) → WAKING → LISTENING → THINKING → SPEAKING → IDLE/LISTENING

整合: 人脸识别 + 语音唤醒 + 语音识别(STT) + 大模型(LLM) + 语音合成(TTS)

ROS 话题关系（关键改进：iat_publish 输出 remap 到 /stt_raw，彻底分离 STT 和 TTS）：
  iat_publish → /stt_raw      → RobotBrain (STT 捕获，仅 LISTENING 状态)
  RobotBrain  → /gpt_in       → qwen.py   (LLM 查询)
  qwen.py     → /voiceWords   → RobotBrain (LLM 回复，仅 THINKING 状态)
  qwen.py     → /voiceWords   → tts_subscribe (TTS 播报 LLM 回复)
  RobotBrain  → /voiceWords   → tts_subscribe (TTS 播报本地回复)
"""

import rospy
import sys
import os
import time
import threading
from std_msgs.msg import String, Bool

# 确保同目录的模块可以被导入（兼容 catkin_install_python 安装环境）
_script_dir = os.path.dirname(os.path.abspath(__file__))
if _script_dir not in sys.path:
    sys.path.insert(0, _script_dir)

from campus_robot.scripts.context_manager import ContextManager, RobotState
from campus_robot.scripts.skill_handler import process_local, build_enriched_prompt


class RobotBrain:
    def __init__(self):
        rospy.init_node("robot_brain", anonymous=False)
        self.ctx = ContextManager()

        # ---- 参数加载 ----
        self.wakeup_word = rospy.get_param("~wakeup_word", "耀武耀武")
        self.face_auto_wake = rospy.get_param("~face_auto_wake", True)
        self.listen_timeout = rospy.get_param("~listen_timeout", 10.0)
        self.followup_timeout = rospy.get_param("~followup_timeout", 8.0)
        self.max_turns = rospy.get_param("~max_turns", 5)
        self.wake_interval = rospy.get_param("~wake_interval", 8.0)

        # ---- 内部状态 ----
        self.last_wake_time = 0
        self.tts_publish_time = 0        # 最后一次 TTS 发布时间
        self.llm_request_time = 0        # 最后一次发给 LLM 的时间
        self.tts_echo_guard = 0.8        # TTS 发布后 N 秒内忽略 /voiceWords
        self.llm_echo_guard = 0.3        # 发给 LLM 后 N 秒内忽略 /voiceWords
        self.current_tts_text = ""       # 正在播报的文本（防自播自收）
        self.llm_response_event = threading.Event()  # LLM 回复到达信号
        self.llm_response_text = ""      # LLM 回复内容

        # ---- 超时定时器引用 ----
        self._listen_timer = None
        self._followup_timer = None

        # ---- ROS 话题 ----
        self._setup_topics()

        # ---- 启动 ----
        rospy.loginfo("=" * 55)
        rospy.loginfo("  校园智能服务机器人 - 中央控制节点已启动")
        rospy.loginfo(f"  唤醒词: {self.wakeup_word}")
        rospy.loginfo(f"  人脸自动唤醒: {self.face_auto_wake}")
        rospy.loginfo(f"  监听超时: {self.listen_timeout}s | 跟进超时: {self.followup_timeout}s")
        rospy.loginfo("=" * 55)
        self._publish_state()

    # ================================================================
    # 话题初始化
    # ================================================================

    def _setup_topics(self):
        # STT 输入话题：iat_publish 被 remap 到 /stt_raw，避免 tts_subscribe 回音
        stt_topic = rospy.get_param("~stt_topic", "/stt_raw")
        # LLM 回复/ TTS 输出共用 /voiceWords（tts_subscribe 仅监听此话题播报）
        llm_tts_topic = rospy.get_param("~llm_tts_topic", "/voiceWords")

        rospy.Subscriber("/voiceWakeup", String, self._on_wakeup)
        rospy.Subscriber(stt_topic, String, self._on_stt)
        rospy.Subscriber(llm_tts_topic, String, self._on_llm_tts)
        rospy.Subscriber("/face_detected", Bool, self._on_face_detected)
        rospy.Subscriber("/face_label", String, self._on_face_label)
        rospy.Subscriber("/voice_command", String, self._on_voice_command)

        self.gpt_in_pub = rospy.Publisher("/gpt_in", String, queue_size=10)
        self.tts_pub = rospy.Publisher(llm_tts_topic, String, queue_size=10)
        self.state_pub = rospy.Publisher("/robot_state", String, queue_size=10)

    # ================================================================
    # 回调: 人脸
    # ================================================================

    def _on_face_detected(self, msg):
        detected = msg.data
        was_detected = self.ctx.face_detected
        self.ctx.face_detected = detected

        if detected and not was_detected:
            rospy.loginfo("👤 人脸出现")
        if not detected and was_detected:
            rospy.loginfo("🙅 人脸消失")

        if detected and self.face_auto_wake and self.ctx.state == RobotState.IDLE:
            now = time.time()
            if now - self.last_wake_time > self.wake_interval:
                rospy.loginfo("🔊 人脸检测触发自动唤醒")
                self._do_wakeup()

    def _on_face_label(self, msg):
        label = msg.data.strip()
        if not label or label == "unknown":
            return
        if label == self.ctx.face_label:
            return

        rospy.loginfo(f"🏷️ 识别身份: {label}")
        self.ctx.face_label = label
        if label != self.ctx.current_user.user_name:
            self.ctx.current_user.user_name = label
            teachers = {"XuDongchuan", "admin", "李老师", "王老师", "张老师"}
            self.ctx.current_user.role = "teacher" if label in teachers else "student"
            rospy.loginfo(f"👤 用户切换: {label} ({self.ctx.current_user.role})")

    # ================================================================
    # 回调: 语音唤醒
    # ================================================================

    def _on_wakeup(self, msg):
        data = msg.data.strip()
        now = time.time()
        if now - self.last_wake_time < self.wake_interval:
            return
        if data in ("start", "wakeup") or self.wakeup_word in data:
            rospy.loginfo(f"🎤 收到唤醒: {data}")
            self._do_wakeup()

    def _do_wakeup(self):
        self.last_wake_time = time.time()
        self.ctx.wake_count += 1
        self.ctx.transition(RobotState.WAKING)
        self._cancel_timers()

        user = self.ctx.get_user_name()
        greeting = f"我在，{user}，请说" if user != "unknown" else "我在，请问有什么可以帮您？"
        self._speak(greeting)
        rospy.sleep(0.5)

        self.ctx.transition(RobotState.LISTENING)
        self._publish_state()
        rospy.loginfo(f"👂 监听中 (超时 {self.listen_timeout}s)")
        self._listen_timer = threading.Timer(self.listen_timeout, self._on_listen_timeout)
        self._listen_timer.start()

    # ================================================================
    # 回调: STT 结果 (来自 /stt_raw，原始 iat_publish 被 remap)
    #   仅在 LISTENING 状态接收
    # ================================================================

    def _on_stt(self, msg):
        text = msg.data.strip()
        if not text:
            return
        if self.ctx.state != RobotState.LISTENING:
            return

        rospy.loginfo(f"🎤 STT: {text}")
        self._cancel_timers()
        self.ctx.record_voice_input(text)
        self.ctx.transition(RobotState.THINKING)
        self._publish_state()
        threading.Thread(target=self._process_input, args=(text,), daemon=True).start()

    # ================================================================
    # 回调: LLM 回复 / TTS 播报 (都走 /voiceWords 话题)
    #   THINKING 状态 → LLM 回复，捕获并唤醒等待线程
    #   SPEAKING 状态 → 正在播报中，忽略
    #   其他状态     → 忽略（自己的 TTS 输出 / 无关消息）
    # ================================================================

    def _on_llm_tts(self, msg):
        text = msg.data.strip()
        if not text:
            return
        now = time.time()

        # 防自播自收：刚通过 /voiceWords 发布了 TTS
        if now - self.tts_publish_time < self.tts_echo_guard:
            return
        if text == self.current_tts_text:
            return

        # THINKING 状态 → 来自 qwen.py 的 LLM 回复
        if self.ctx.state == RobotState.THINKING:
            rospy.loginfo(f"🤖 LLM: {text[:80]}...")
            self.llm_response_text = text
            self.llm_response_event.set()

    # ================================================================
    # 回调: 终端文本指令
    # ================================================================

    def _on_voice_command(self, msg):
        text = msg.data.strip()
        if not text:
            return
        rospy.loginfo(f"⌨️ 文本指令: {text}")
        self._cancel_timers()
        self.ctx.record_voice_input(text)
        self.ctx.transition(RobotState.THINKING)
        self._publish_state()
        threading.Thread(target=self._process_input, args=(text,), daemon=True).start()

    # ================================================================
    # 核心处理
    # ================================================================

    def _process_input(self, user_input):
        user_name = self.ctx.get_user_name()
        role = self.ctx.get_role()
        rospy.loginfo(f"⚙️ 处理: user={user_name} role={role}")

        # 1. 本地技能
        local_result, handled = process_local(user_input, user_name, role)
        if handled:
            rospy.loginfo(f"📦 本地技能 → {local_result[:60]}...")
            self._on_response_ready(local_result, need_speak=True)
            return

        # 2. 调用大模型
        rospy.loginfo("☁️ 调用大模型...")
        enriched = build_enriched_prompt(user_input, user_name, role)
        self.llm_request_time = time.time()

        # 重置事件，准备接收 LLM 回复
        self.llm_response_event.clear()
        self.llm_response_text = ""
        self.gpt_in_pub.publish(enriched)

        # 等待 LLM 回复（qwen.py → /voiceWords → _on_llm_tts 在 THINKING 状态捕获）
        if self.llm_response_event.wait(timeout=15.0):
            response = self.llm_response_text
        else:
            rospy.logwarn("⏰ LLM 回复超时")
            response = "抱歉，我暂时无法回答，请稍后再试"

        # 确保还在 THINKING 状态
        if self.ctx.state == RobotState.THINKING:
            # need_speak=False: qwen.py 已经把回复发到 /voiceWords，不用再发一遍
            self._on_response_ready(response, need_speak=False)

    # ================================================================
    # 响应就绪
    # ================================================================

    def _on_response_ready(self, response_text, need_speak=True):
        if self.ctx.state == RobotState.SPEAKING:
            return

        self.ctx.record_response(response_text)
        self.ctx.transition(RobotState.SPEAKING)
        self._publish_state()

        if need_speak:
            # 本地技能回复：需要自己发到 /voiceWords 让 tts_subscribe 播报
            self._speak(response_text)
        else:
            # LLM 回复：qwen.py 已经发到 /voiceWords，只设守卫即可
            self.current_tts_text = response_text
            self.tts_publish_time = time.time()
            rospy.loginfo(f"🔊 TTS(LLM): {response_text[:60]}...")

        # 等待 TTS 播报完成
        tts_duration = self._estimate_tts_duration(response_text)
        rospy.sleep(tts_duration)

        # 休眠期间状态可能被其他回调改变（如手动唤醒），检查后决定
        if self.ctx.state != RobotState.SPEAKING:
            return

        # 判断下一步
        if self.ctx.current_user.turn_count >= self.max_turns:
            rospy.loginfo("🔚 达到最大对话轮数，待机")
            self._go_idle()
        elif not self.ctx.face_detected:
            rospy.loginfo("🙅 人脸已离开，待机")
            self._go_idle()
        else:
            rospy.loginfo(f"👂 等待跟进 (超时 {self.followup_timeout}s)")
            self.ctx.transition(RobotState.LISTENING)
            self._publish_state()
            self._followup_timer = threading.Timer(self.followup_timeout, self._on_followup_timeout)
            self._followup_timer.start()

    # ================================================================
    # TTS
    # ================================================================

    def _speak(self, text):
        self.current_tts_text = text
        self.tts_publish_time = time.time()
        self.tts_pub.publish(text)
        rospy.loginfo(f"🔊 TTS: {text[:60]}...")

    @staticmethod
    def _estimate_tts_duration(text):
        chars = len(text.replace("\n", "").replace(" ", ""))
        return max(2.0, min(chars / 3.0 * 1.3, 20.0))

    # ================================================================
    # 超时 & 状态切换
    # ================================================================

    def _cancel_timers(self):
        for t in (self._listen_timer, self._followup_timer):
            if t and t.is_alive():
                t.cancel()

    def _on_listen_timeout(self):
        if self.ctx.state == RobotState.LISTENING:
            rospy.loginfo("⏰ 监听超时，待机")
            self._go_idle()

    def _on_followup_timeout(self):
        if self.ctx.state == RobotState.LISTENING:
            rospy.loginfo("⏰ 跟进超时，待机")
            self._go_idle()

    def _go_idle(self):
        self._cancel_timers()
        self.ctx.transition(RobotState.IDLE)
        self.current_tts_text = ""
        self._publish_state()

    def _publish_state(self):
        self.state_pub.publish(self.ctx.state.value)
        rospy.loginfo(f"📡 [{self.ctx.state.value}] {self.ctx.summary()}")

    # ================================================================
    # 主循环
    # ================================================================

    def run(self):
        rate = rospy.Rate(5)
        while not rospy.is_shutdown():
            if self.ctx.state == RobotState.IDLE:
                if self.ctx.face_detected and self.face_auto_wake:
                    now = time.time()
                    if now - self.last_wake_time > self.wake_interval:
                        self._do_wakeup()

            # 人脸离开超过 15 秒 → 自动休眠
            if self.ctx.state != RobotState.IDLE and not self.ctx.face_detected:
                if self.ctx.state_duration() > 15.0:
                    rospy.loginfo("💤 长时间无人脸，休眠")
                    self._go_idle()

            rate.sleep()


if __name__ == "__main__":
    try:
        RobotBrain().run()
    except rospy.ROSInterruptException:
        pass