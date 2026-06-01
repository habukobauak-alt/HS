#!/usr/bin/env python3
import rospy
from std_msgs.msg import String
import time

def print_speech_bubble(text):
    """
    用漂亮的气泡框打印语音播报内容
    """
    # ANSI 颜色代码
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

    # 计算边框长度
    text_length = len(text)
    border = "=" * (text_length + 6)
    
    print(f"\n{OKCYAN}{border}{ENDC}")
    print(f"{OKCYAN}||   {ENDC}{BOLD}{text}{ENDC}   {OKCYAN}||{ENDC}")
    print(f"{OKCYAN}{border}{ENDC}")
    print(f"{OKGREEN}🔊 [语音播报完毕]{ENDC}\n")

def callback(data):
    response = data.data
    
    # 模拟“正在思考”的延迟，增加真实感
    print(f"\033[93m[系统] 正在处理中...\033[0m")
    time.sleep(0.5) 
    
    print(f"\033[95m[系统] 正在语音播报...\033[0m")
    time.sleep(0.3)
    
    # 漂亮地打印结果
    print_speech_bubble(response)

def listener():
    rospy.init_node('sim_tts_subscriber', anonymous=True)
    print("\033[1;34m" + "="*50 + "\033[0m")
    print("\033[1;34m   🤖 校园智能考勤机器人语音系统已启动   \033[0m")
    print("\033[1;34m" + "="*50 + "\033[0m")
    rospy.Subscriber('/voice_response', String, callback)
    rospy.spin()

if __name__ == '__main__':
    listener()
