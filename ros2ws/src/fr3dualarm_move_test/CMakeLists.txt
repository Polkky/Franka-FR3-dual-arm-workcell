cmake_minimum_required(VERSION 3.8)
project(fr3dualarm_move_test)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(moveit_ros_planning_interface REQUIRED)

if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  set(ament_cmake_copyright_FOUND TRUE)
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

add_executable(move_home src/move_default.cpp)
install(TARGETS
  move_home
  DESTINATION lib/${PROJECT_NAME})
ament_target_dependencies(move_home rclcpp moveit_ros_planning_interface)

ament_package()
