cmake_minimum_required(VERSION 3.8)
project(nav2_playground_bringup)

find_package(ament_cmake REQUIRED)

install(DIRECTORY launch params maps rviz
  DESTINATION share/${PROJECT_NAME}
)

install(PROGRAMS
  scripts/publish_initial_pose.py
  DESTINATION lib/${PROJECT_NAME}
)

ament_package()
