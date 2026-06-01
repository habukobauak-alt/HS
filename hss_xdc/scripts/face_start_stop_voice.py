# #!/usr/bin/env python3
# # -*- coding: utf-8 -*-
# import rospy
# from std_msgs.msg import Bool, String
# import subprocess
# import os
# import time

# class FaceStartStopVoice:
#     def __init__(self):
#         rospy.init_node("face_voice_controller")
        
#         self.face_sub = rospy.Subscriber("/face_detected", Bool, self.face_cb)
#         self.wake_pub = rospy.Publisher("/voiceWakeup", String, queue_size=10)
        
#         self.iat_process = None
#         self.DELAY = 2.0
#         self.last_face_time = time.time()

#         rospy.loginfo("✅ 人脸语音控制(最终完美版) 启动")
#         self.loop()

#     def face_cb(self, msg):
#         if msg.data:
#             self.last_face_time = time.time()

#     def loop(self):
#         rate = rospy.Rate(10)
#         while not rospy.is_shutdown():
#             now = time.time()
#             has_face = now - self.last_face_time < self.DELAY

#             # 有人脸：启动语音
#             if has_face:
#                 if self.iat_process is None or self.iat_process.poll() is not None:
#                     rospy.loginfo("👤 人脸稳定 → 启动语音识别")
#                     # 🔥 修复：正确的包名 jupiterobot2_voice_xf
#                     os.system("killall -9 voiceRecognition 2>/dev/null")
#                     time.sleep(0.2)

#                     self.iat_process = subprocess.Popen(
#                         ["rosrun", "jupiterobot2_voice_xf", "iat_publish"]
#                     )

#                     rospy.loginfo("⏳ 等待节点初始化...")
#                     while not rospy.is_shutdown() and self.wake_pub.get_num_connections() == 0:
#                         time.sleep(0.1)

#                     self.wake_pub.publish("start")
#                     rospy.loginfo("🔊 唤醒成功，开始说话！")

#             # 无人脸：关闭语音
#             else:
#                 if self.iat_process is not None and self.iat_process.poll() is None:
#                     rospy.loginfo("🙅 人脸离开 → 关闭语音")
#                     os.system("killall -9 voiceRecognition 2>/dev/null")
#                     self.iat_process = None

#             rate.sleep()

# if __name__ == "__main__":
#     try:
#         FaceStartStopVoice()
#     except rospy.ROSInterruptException:
#         os.system("killall -9 voiceRecognition 2>/dev/null")


#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
from std_msgs.msg import Bool, String
import subprocess
import time

class FaceStartStopVoice:
    def __init__(self):
        rospy.init_node("face_voice_controller")
        self.face_sub = rospy.Subscriber("/face_detected", Bool, self.face_cb)
        self.wake_pub = rospy.Publisher("/voiceWakeup", String, queue_size=10)

        # 常驻标志：只启动一次 iat_publish
        self.iat_process = None
        self.last_face_time = 0
        self.DELAY = 2.0           # 人脸稳定需持续多少秒
        self.WAKE_INTERVAL = 8.0   # 每 8 秒唤醒一次（因为识别窗口约 10 秒）
        self.last_wake_time = 0

        rospy.loginfo("✅ 启动人脸语音控制器（常驻版本）")

        # 启动语音识别进程（仅一次）
        self.start_iat_publish()
        rospy.sleep(1)  # 等待节点注册

        self.loop()

    def start_iat_publish(self):
        """只启动一次 iat_publish 进程"""
        if self.iat_process is None:
            rospy.loginfo("🚀 启动常驻语音识别节点 iat_publish")
            self.iat_process = subprocess.Popen(
                ["rosrun", "jupiterobot2_voice_xf", "iat_publish"]
            )
            # 等待话题连接就绪
            while not rospy.is_shutdown() and self.wake_pub.get_num_connections() == 0:
                time.sleep(0.2)

    def face_cb(self, msg):
        if msg.data:
            self.last_face_time = time.time()

    def loop(self):
        rate = rospy.Rate(10)
        while not rospy.is_shutdown():
            now = time.time()
            has_face = (now - self.last_face_time) < self.DELAY

            # 有人脸且距离上次唤醒时间超过 WAKE_INTERVAL
            if has_face and (now - self.last_wake_time) > self.WAKE_INTERVAL:
                rospy.loginfo("👤 人脸稳定 → 发送唤醒指令")
                self.wake_pub.publish("start")
                self.last_wake_time = now

            # 无人脸时什么都不做（iat_publish 自动休眠，无需杀死）
            rate.sleep()

    def __del__(self):
        # 程序退出时关闭子进程（可选）
        if self.iat_process is not None:
            self.iat_process.terminate()

if __name__ == "__main__":
    try:
        FaceStartStopVoice()
    except rospy.ROSInterruptException:
        pass