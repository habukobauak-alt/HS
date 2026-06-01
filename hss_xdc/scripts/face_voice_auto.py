#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import rospy
from std_msgs.msg import Bool, String

class FaceVoiceAuto:
    def __init__(self):
        rospy.init_node("face_voice_auto")

        self.face_det_sub = rospy.Subscriber("/face_detected", Bool, self.det_cb)
        self.face_label_sub = rospy.Subscriber("/face_label", String, self.label_cb)

        self.wake_pub = rospy.Publisher("/voiceWakeup", String, queue_size=10)

        self.has_face = False
        self.is_listening = False
        self.face_role = "unknown"

        rospy.loginfo("✅ 人脸检测+身份标签+自动唤醒 已启动")
        rospy.spin()

    def det_cb(self, msg):
        self.has_face = msg.data
        if self.has_face and not self.is_listening:
            rospy.loginfo("👤 检测到人脸，自动唤醒语音交互")
            self.wake_pub.publish("start")
            self.is_listening = True
        if not self.has_face and self.is_listening:
            rospy.loginfo("🙅 人脸离开，语音待机")
            self.is_listening = False

    def label_cb(self, msg):
        self.face_role = msg.data
        rospy.loginfo("🏷️ 当前身份：%s", self.face_role)

if __name__ == "__main__":
    try:
        FaceVoiceAuto()
    except rospy.ROSInterruptException:
        pass
