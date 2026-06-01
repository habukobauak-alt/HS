#!/usr/bin/env python3
import rospy
from std_msgs.msg import String
from datetime import datetime
import threading

# 全局变量
tts_pub = None
timetable_db = {
    "今天": "第1节 ROS机器人技术, 第2节 机器视觉, 第3节 项目实践",
    "明天": "第1节 高等数学, 第2节 英语, 第3节 体育"
}
is_wakeup = False  # 唤醒标记
voice_input = ""   # 存储语音输入

def wakeup_callback(data):
    """处理唤醒：收到唤醒指令后，主动提示用户说指令"""
    global is_wakeup
    wakeup_data = data.data.strip()
    if wakeup_data in ["wakeup", "小星小星"]:
        is_wakeup = True
        tts_pub.publish("我在，请说出您的指令，比如打卡、查询课表")
        rospy.loginfo("✅ 机器人已唤醒，等待您说指令...")
        
        # 启动一个线程，等待用户输入（模拟语音识别）
        threading.Thread(target=wait_for_voice_input).start()

def wait_for_voice_input():
    """模拟语音输入（适配无独立识别话题的机器人）"""
    global is_wakeup, voice_input
    if not is_wakeup:
        return
    
    # 提示用户：这里可以替换成机器人真实的语音输入读取逻辑
    rospy.loginfo("\n📢 请对着机器人说出指令（打卡/查询课表/修改课表），说完后按回车确认：")
    voice_input = input().strip()  # 终端输入模拟语音（实际机器人会自动获取）
    
    # 处理指令
    if voice_input:
        process_command(voice_input)
    is_wakeup = False  # 处理完自动休眠

def process_command(user_input):
    """统一处理所有指令（语音/终端）"""
    global tts_pub, timetable_db
    rospy.loginfo(f"📥 收到指令: {user_input}")
    reply = "抱歉，我没听懂，请说 打卡、查询课表、修改今天/明天课表为XXX"

    # 1. 打卡逻辑
    if "打卡" in user_input:
        now = datetime.now()
        h, m = now.hour, now.minute
        if h < 8 or (h == 8 and m <= 30):
            reply = "打卡成功，正常出勤"
        else:
            reply = "打卡成功，您已迟到"

    # 2. 课表查询
    elif "课表" in user_input and "修改" not in user_input:
        day = "明天" if "明天" in user_input else "今天"
        reply = f"{day}的课表是：{timetable_db[day]}"

    # 3. 课表修改
    elif "修改" in user_input and "课表" in user_input:
        day = "明天" if "明天" in user_input else "今天"
        if "为" in user_input:
            new_content = user_input.split("为")[1].strip()
            timetable_db[day] = new_content
            reply = f"{day}的课表已修改为：{new_content}"

    # 4. 请假查询
    elif "请假" in user_input:
        reply = "查询成功：您当前无有效请假记录"

    # 播报结果
    tts_pub.publish(reply)
    rospy.loginfo(f"🤖 机器人回复: {reply}")

def terminal_callback(data):
    """处理终端手动指令（保底方案）"""
    process_command(data.data.strip())

if __name__ == "__main__":
    rospy.init_node("jupiter_attendance_final")
    
    # 1. 订阅唤醒话题（机器人原生）
    rospy.Subscriber("/voiceWakeup", String, wakeup_callback)
    
    # 2. 订阅终端指令话题（保底）
    rospy.Subscriber("/voice_command", String, terminal_callback)
    
    # 3. 发布播报指令（机器人原生）
    tts_pub = rospy.Publisher("/voiceWords", String, queue_size=10)

    rospy.loginfo("="*50)
    rospy.loginfo("🎯 木星机器人考勤系统（终极适配版）已启动")
    rospy.loginfo("👉 方式1（语音）：先唤醒，再对着机器人说话（终端输入模拟）")
    rospy.loginfo("👉 方式2（终端）：rostopic pub /voice_command std_msgs/String 'data: 打卡' -1")
    rospy.loginfo("="*50)
    rospy.spin()