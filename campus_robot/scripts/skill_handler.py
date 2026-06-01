#!/usr/bin/env python3
"""本地技能处理：考勤、课表、成绩、班车、景点、活动等"""

from datetime import datetime


# ============================================================
# 内存数据库（模拟，不依赖外部数据库）
# ============================================================

STUDENT_DB = {
    "XuDongchuan": {
        "class": "计科2班",
        "schedule": {
            "周一": "高数、英语、数据结构；计算机组成、C++；数据结构实验",
            "周二": "线代、大英、物理；计组实验、形势与政策",
            "周三": "高数、数据结构、体育；C++实验、物理实验",
            "周四": "线代、大英、计组；思修、创新创业；C++实验",
            "周五": "高数、物理、数据结构；物理实验、心理健康",
        },
        "grades": {"高数": 87, "大英": 87, "数据结构": 90, "计组": 80, "C++": 91, "线代": 83, "物理": 80},
        "todos": ["教学评价5.25截止", "学费缴费6.10截止", "5.28数据结构考试", "四六级报名5.30截止"],
    },
    "HanShuangshuang": {
        "class": "计科3班",
        "schedule": {
            "周一": "高数、大英、数据结构；计组、C++",
            "周二": "线代、物理、大英；形势与政策、物理实验；计组实验",
            "周三": "高数、数据结构、体育；C++实验、物理实验",
            "周四": "线代、大英、计组；思修、创新创业；数据结构实验",
            "周五": "高数、物理、数据结构；心理健康、C++实验",
        },
        "grades": {"高数": 91, "大英": 94, "数据结构": 87, "计组": 86, "C++": 89, "线代": 88, "物理": 84},
        "todos": ["教学评价5.25截止", "住宿费6.5截止", "5.28数据结构考试", "5.24计算机协会面试"],
    },
}

# 班车信息
SHUTTLE_INFO = {
    "运行时间": "工作日6:30-22:00，周末7:00-21:00",
    "发车间隔": "平峰15分钟，高峰10分钟",
    "站点": "南门→图书馆→教学楼→食堂→宿舍→北门→南门",
    "跨校区": "主校区↔舜耕校区，工作日定点发车",
}

# 景点信息
SCENIC_SPOTS = {
    "泉城公园": "1.2公里，步行15分钟，免费",
    "英雄山": "2公里，公交27路，免费",
    "趵突泉": "4公里，K51路，门票40元",
    "大明湖": "5公里，K11路，免费",
    "千佛山": "3公里，K64路，门票30元",
    "济大夜市": "0.5公里，18:00-23:00",
    "济南战役纪念馆": "2.5公里，42路，免费",
}

# 近期活动
CAMPUS_ACTIVITIES = [
    "5月24日14:00 计算机协会换届面试 大学生活动中心302",
    "5月25日19:00 校园歌手大赛决赛 大礼堂",
    "5月26日9:00 春季运动会 主校区田径场",
    "5月27日14:00 人工智能讲座 图书馆报告厅",
]

# 全体学生课表
CLASS_SCHEDULE = {
    "计科2班": {
        "周一": "高数、英语、数据结构；计算机组成、C++；数据结构实验",
        "周二": "线代、大英、物理；计组实验、形势与政策",
        "周三": "高数、数据结构、体育；C++实验、物理实验",
        "周四": "线代、大英、计组；思修、创新创业；C++实验",
        "周五": "高数、物理、数据结构；物理实验、心理健康",
    },
    "计科3班": {
        "周一": "高数、大英、数据结构；计组、C++",
        "周二": "线代、物理、大英；形势与政策、物理实验；计组实验",
        "周三": "高数、数据结构、体育；C++实验、物理实验",
        "周四": "线代、大英、计组；思修、创新创业；数据结构实验",
        "周五": "高数、物理、数据结构；心理健康、C++实验",
    },
}

LEAVE_RECORDS = {}  # {name: [{"reason": ..., "date": ..., "status": ...}]}


# ============================================================
# 意图识别
# ============================================================

def detect_intent(text):
    """识别用户意图，返回意图类型"""
    text_lower = text.lower()
    if any(kw in text_lower for kw in ["打卡", "考勤", "签到"]):
        return "attendance"
    if any(kw in text_lower for kw in ["课表", "课程", "什么课", "上什么", "上课"]):
        return "schedule"
    if any(kw in text_lower for kw in ["成绩", "分数", "绩点", "考了多少"]):
        return "grade"
    if any(kw in text_lower for kw in ["待办", "作业", "截止", "ddl"]):
        return "todo"
    if any(kw in text_lower for kw in ["班车", "校车", "交通", "公交"]):
        return "shuttle"
    if any(kw in text_lower for kw in ["景点", "游玩", "附近", "周边"]):
        return "scenic"
    if any(kw in text_lower for kw in ["活动", "讲座", "比赛", "运动会", "歌手"]):
        return "activity"
    if any(kw in text_lower for kw in ["几点", "日期", "星期", "时间", "今天几号"]):
        return "time_query"
    if any(kw in text_lower for kw in ["请假"]):
        return "leave"
    if any(kw in text_lower for kw in ["你好", "你是谁", "介绍", "功能", "你能做什么", "帮助"]):
        return "greeting"
    return "general"


# ============================================================
# 技能处理函数
# ============================================================

def handle_attendance(user_name, role):
    """考勤打卡：早8:00前正常 / 午13:30前正常 / 晚18:30前正常"""
    now = datetime.now()
    h, m = now.hour, now.minute
    t = h * 60 + m  # 分钟数

    if t <= 8 * 60:
        status = "早上打卡，正常出勤"
    elif t <= 13 * 60 + 30:
        status = "中午打卡，正常出勤"
    elif t <= 18 * 60 + 30:
        status = "晚上打卡，正常出勤"
    else:
        status = "已过打卡时间"

    return f"{user_name}，{now.strftime('%H:%M')} 打卡成功，{status}"


def handle_schedule(user_name, role, text):
    """课表查询"""
    student = STUDENT_DB.get(user_name)
    if not student:
        return "请先完成人脸识别，以便查询您的课表"

    day = "今天"
    for d in ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]:
        if d in text:
            day = d
            break
    if "明天" in text:
        weekday = datetime.now().weekday()  # 0=Mon
        days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        day = days[(weekday + 1) % 7]
    if "昨天" in text:
        weekday = datetime.now().weekday()
        days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        day = days[(weekday - 1) % 7]
    # 如果没指定日期，默认今天
    if day == "今天":
        weekday = datetime.now().weekday()
        days = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
        day = days[weekday]

    schedule = student["schedule"].get(day, "无课程安排")
    return f"{user_name}，{day}的课表：{schedule}"


def handle_grades(user_name, role):
    """成绩查询"""
    student = STUDENT_DB.get(user_name)
    if not student:
        return "请先完成人脸识别"

    grades = student["grades"]
    lines = [f"{k}: {v}分" for k, v in grades.items()]
    avg = sum(grades.values()) / len(grades)
    return f"{user_name}的成绩：{'，'.join(lines)}，平均分 {avg:.1f}"


def handle_todos(user_name, role):
    """待办查询"""
    student = STUDENT_DB.get(user_name)
    if not student:
        return "请先完成人脸识别"

    todos = student["todos"]
    return f"{user_name}的待办事项：{'；'.join(todos)}"


def handle_shuttle(text):
    """班车查询"""
    lines = [f"  {k}: {v}" for k, v in SHUTTLE_INFO.items()]
    return "校园班车信息：\n" + "\n".join(lines)


def handle_scenic(text):
    """景点查询"""
    for name, info in SCENIC_SPOTS.items():
        if name in text:
            return f"{name}：{info}"
    lines = [f"  {k}: {v}" for k, v in SCENIC_SPOTS.items()]
    return "济大周边景点：\n" + "\n".join(lines)


def handle_activities(text):
    """活动查询"""
    return "近期校园活动：\n" + "\n".join(f"  - {a}" for a in CAMPUS_ACTIVITIES)


def handle_time_query(text):
    """时间查询"""
    now = datetime.now()
    weekdays = ["周一", "周二", "周三", "周四", "周五", "周六", "周日"]
    return f"现在是 {now.strftime('%Y年%m月%d日')} {weekdays[now.weekday()]} {now.strftime('%H:%M:%S')}"


def handle_leave(user_name, role, text):
    """请假处理"""
    if role == "student":
        reason = "未说明"
        if "因为" in text:
            reason = text.split("因为")[-1].strip()
        elif "原因" in text:
            reason = text.split("原因")[-1].strip().lstrip("是为：")
        # 记录请假
        if user_name not in LEAVE_RECORDS:
            LEAVE_RECORDS[user_name] = []
        LEAVE_RECORDS[user_name].append({
            "reason": reason,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "status": "待审核"
        })
        return f"{user_name}，请假申请已提交，原因：{reason}，请等待老师审核"
    elif role == "teacher":
        return "教师端请假管理：请说明学生姓名和操作（录入/修改/查询）"
    return "请先完成人脸识别"


def handle_greeting(user_name):
    """问候与功能介绍"""
    if user_name and user_name != "unknown":
        greeting = f"你好{user_name}！"
    else:
        greeting = "你好！"
    return (
        f"{greeting}我是济南大学校园智能服务机器人。\n"
        "我可以帮您：打卡考勤、查询课表、查成绩、查待办、查班车、查景点、查校园活动。\n"
        "请说出您的需求！"
    )


def handle_all_class_attendance(teacher_name, text):
    """教师查全班考勤"""
    # 确定班级
    target_class = None
    for name, info in STUDENT_DB.items():
        if info["class"] in text:
            target_class = info["class"]
            break
    if not target_class:
        return "请指定班级，例如：查询计科2班考勤"

    students_in_class = [n for n, i in STUDENT_DB.items() if i["class"] == target_class]
    now = datetime.now()
    status = "正常" if now.hour < 8 else "可能迟到"
    lines = [f"  {s}: {status}" for s in students_in_class]
    return f"{target_class}考勤情况（{now.strftime('%m月%d日')}）：\n" + "\n".join(lines)


# ============================================================
# 统一调度
# ============================================================

def process_local(user_input, user_name, role):
    """
    处理用户输入，优先本地技能，无法处理则返回 None（交给大模型）
    返回: (response_text, was_handled_locally)
    """
    intent = detect_intent(user_input)

    handler_map = {
        "attendance": handle_attendance,
        "schedule": handle_schedule,
        "grade": handle_grades,
        "todo": handle_todos,
        "shuttle": handle_shuttle,
        "scenic": handle_scenic,
        "activity": handle_activities,
        "time_query": handle_time_query,
        "greeting": handle_greeting,
    }

    if intent in handler_map:
        fn = handler_map[intent]
        # 根据函数签名传递参数
        import inspect
        sig = inspect.signature(fn)
        kwargs = {}
        if "user_name" in sig.parameters:
            kwargs["user_name"] = user_name
        if "role" in sig.parameters:
            kwargs["role"] = role
        if "text" in sig.parameters:
            kwargs["text"] = user_input
        return fn(**kwargs), True

    # 请假处理：学生本地处理，教师交给大模型
    if intent == "leave" and role == "student":
        return handle_leave(user_name, role, user_input), True

    # 教师查全班考勤
    if role == "teacher" and intent == "attendance" and "全班" in user_input:
        return handle_all_class_attendance(user_name, user_input), True

    # 无法本地处理，交给大模型
    return None, False


def build_enriched_prompt(user_input, user_name, role):
    """
    为无法本地处理的查询，构建增强 prompt
    注入用户身份、课表等信息，帮助大模型准确回答
    """
    parts = [f"用户身份：{user_name}，角色：{role}"]

    if user_name in STUDENT_DB:
        student = STUDENT_DB[user_name]
        parts.append(f"班级：{student['class']}")
        parts.append("课表：" + "；".join(f"{d}: {c}" for d, c in student["schedule"].items()))
        parts.append("成绩：" + "，".join(f"{k}: {v}" for k, v in student["grades"].items()))
        parts.append("待办：" + "；".join(student["todos"]))

    parts.append("班车信息：" + SHUTTLE_INFO["运行时间"] + "，" + SHUTTLE_INFO["发车间隔"])
    parts.append("景点：" + "；".join(f"{k}({v})" for k, v in SCENIC_SPOTS.items()))
    parts.append("活动：" + "；".join(CAMPUS_ACTIVITIES))
    parts.append(f"\n用户问题：{user_input}")

    return "\n".join(parts)