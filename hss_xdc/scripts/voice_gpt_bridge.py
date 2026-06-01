#!/usr/bin/env python3
import rospy
from std_msgs.msg import String

def asr_callback(msg):
    # 把语音识别到的文字，自动转发给大模型
    gpt_in_pub.publish(msg.data)
    rospy.loginfo(f"🎤 语音识别指令：{msg.data}")

if __name__ == "__main__":
    rospy.init_node("voice_to_gpt_bridge")
    # 订阅语音识别结果
    rospy.Subscriber("/voiceWords", String, asr_callback)
    # 发布到大模型输入话题
    gpt_in_pub = rospy.Publisher("/gpt_in", String, queue_size=10)
    rospy.loginfo("✅ 语音→大模型 桥接节点启动成功")
    rospy.spin()
