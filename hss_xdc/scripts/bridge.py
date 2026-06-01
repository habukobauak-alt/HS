#!/usr/bin/env python3
import rospy
from std_msgs.msg import String

def callback(msg):
    pub.publish(msg)

rospy.init_node('bridge_voice_to_gpt')
sub = rospy.Subscriber('/voiceWords', String, callback)   # 实际识别话题
pub = rospy.Publisher('/gpt_in', String, queue_size=10)
rospy.spin()