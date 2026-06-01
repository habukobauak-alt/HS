#!/usr/bin/env python3
"""对话上下文管理：会话状态、用户身份、对话历史"""

from enum import Enum
from datetime import datetime
from collections import deque


class RobotState(Enum):
    IDLE = "idle"               # 待机，等待唤醒
    WAKING = "waking"           # 正在唤醒中
    LISTENING = "listening"     # 正在听用户说话
    THINKING = "thinking"       # 正在处理/思考
    SPEAKING = "speaking"       # 正在播报回复


class UserSession:
    """单个用户的会话上下文"""

    def __init__(self, user_name="unknown", role="unknown"):
        self.user_name = user_name
        self.role = role                      # "teacher" / "student" / "unknown"
        self.history = deque(maxlen=10)       # 最近对话轮次
        self.last_active = datetime.now()
        self.turn_count = 0

    def add_turn(self, user_input, robot_response):
        self.history.append({
            "time": datetime.now(),
            "user": user_input,
            "robot": robot_response
        })
        self.last_active = datetime.now()
        self.turn_count += 1

    def get_context_prompt(self):
        """生成上下文提示，注入给大模型"""
        if not self.history:
            return ""
        lines = ["近期对话历史："]
        for h in list(self.history)[-3:]:  # 最近3轮
            lines.append(f"  用户: {h['user']}")
            lines.append(f"  机器人: {h['robot']}")
        return "\n".join(lines)

    def idle_seconds(self):
        return (datetime.now() - self.last_active).total_seconds()


class ContextManager:
    """全局上下文管理器"""

    def __init__(self):
        self.state = RobotState.IDLE
        self.current_user = UserSession()
        self.face_detected = False
        self.face_label = "unknown"
        self.last_voice_input = ""
        self.last_robot_response = ""
        self.state_changed_at = datetime.now()
        self.wake_count = 0

    # ---- 状态管理 ----

    def transition(self, new_state):
        old = self.state
        self.state = new_state
        self.state_changed_at = datetime.now()
        return old != new_state  # 返回是否真的发生了状态切换

    def state_duration(self):
        return (datetime.now() - self.state_changed_at).total_seconds()

    # ---- 人脸 ----

    def update_face(self, detected, label="unknown"):
        self.face_detected = detected
        if label and label != "unknown":
            self.face_label = label
        if self.face_label != "unknown" and self.current_user.user_name == "unknown":
            self.current_user.user_name = self.face_label
            self.current_user.role = self._classify_role(self.face_label)

    def _classify_role(self, label):
        teachers = {"XuDongchuan", "admin", "李老师", "王老师", "张老师"}
        if label in teachers:
            return "teacher"
        return "student"

    # ---- 对话 ----

    def record_voice_input(self, text):
        self.last_voice_input = text

    def record_response(self, text):
        self.last_robot_response = text
        self.current_user.add_turn(self.last_voice_input, text)

    def start_new_session(self, user_name="unknown"):
        """切换用户时创建新会话"""
        role = self._classify_role(user_name)
        self.current_user = UserSession(user_name, role)
        self.turn_count = 0

    def should_auto_idle(self, timeout):
        return self.state_duration() > timeout

    def is_teacher(self):
        return self.current_user.role == "teacher"

    def is_student(self):
        return self.current_user.role == "student"

    def is_unknown(self):
        return self.current_user.role == "unknown"

    def get_user_name(self):
        return self.current_user.user_name

    def get_role(self):
        return self.current_user.role

    def get_context_prompt(self):
        return self.current_user.get_context_prompt()

    def summary(self):
        return (
            f"State={self.state.value} | "
            f"User={self.current_user.user_name}({self.current_user.role}) | "
            f"Face={self.face_label} | "
            f"Turns={self.current_user.turn_count}"
        )