#!/usr/bin/env python
import rospy
from std_msgs.msg import String

def callback(data):
    # 收到消息后自动执行的函数
    rospy.loginfo(rospy.get_caller_id() + " I heard %s", data.data)
    
def listener():
    # 初始化ROS节点，anonymous=True 自动生成唯一节点名
    rospy.init_node('listener', anonymous=True)

    # 订阅话题 "chatter"，消息类型 String，收到消息调用 callback
    rospy.Subscriber("chatter", String, callback)

    # 保持节点运行，等待消息
    rospy.spin()

if __name__ == '__main__':
    try:
        listener()
    except rospy.ROSInterruptException:
        pass
