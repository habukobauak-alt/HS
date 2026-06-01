#!/usr/bin/env python3
import rospy
from std_msgs.msg import String

def talker():
    rospy.init_node('sim_voice_publisher', anonymous=True)
    pub = rospy.Publisher('/voice_command', String, queue_size=10)
    rate = rospy.Rate(1) # 1秒发布一次
    
    # 这里只是占位，演示时我们用 rostopic pub 手动发指令
    command = "待机中..."
    
    while not rospy.is_shutdown():
        # rospy.loginfo(f"[语音识别] 听到: {command}")
        # pub.publish(command)
        rate.sleep()

if __name__ == '__main__':
    try:
        talker()
    except rospy.ROSInterruptException:
        pass
