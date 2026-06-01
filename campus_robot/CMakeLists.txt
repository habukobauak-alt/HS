cmake_minimum_required(VERSION 3.0.2)
project(campus_robot)

find_package(catkin REQUIRED)

catkin_package()

# 安装脚本和配置文件
catkin_install_python(PROGRAMS
  scripts/robot_brain.py
  scripts/skill_handler.py
  scripts/context_manager.py
  scripts/terminal_chat.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

install(DIRECTORY launch config
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}
)
