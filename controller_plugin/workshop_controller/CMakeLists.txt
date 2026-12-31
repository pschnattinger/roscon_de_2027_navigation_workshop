cmake_minimum_required(VERSION 3.20)
project(workshop_controller)

if(NOT CMAKE_CXX_STANDARD)
  set(CMAKE_CXX_STANDARD 17)
endif()
add_compile_options(-Wall -Wextra -Wpedantic)

find_package(ament_cmake REQUIRED)
find_package(geometry_msgs REQUIRED)
find_package(nav2_core REQUIRED)
find_package(nav2_costmap_2d REQUIRED)
find_package(nav2_ros_common REQUIRED)
find_package(nav2_util REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(pluginlib REQUIRED)
find_package(rclcpp REQUIRED)
find_package(tf2 REQUIRED)

# The exercise lives in src/. To build the reference solution instead:
#   colcon build --cmake-args -DUSE_SOLUTION=ON
option(USE_SOLUTION "Build solution/carrot_controller.cpp instead of src/" OFF)
if(USE_SOLUTION)
  set(CONTROLLER_SOURCE solution/carrot_controller.cpp)
else()
  set(CONTROLLER_SOURCE src/carrot_controller.cpp)
endif()
message(STATUS "workshop_controller: building ${CONTROLLER_SOURCE}")

add_library(${PROJECT_NAME} SHARED ${CONTROLLER_SOURCE})
target_include_directories(${PROJECT_NAME} PUBLIC
  "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
  "$<INSTALL_INTERFACE:include/${PROJECT_NAME}>")
target_link_libraries(${PROJECT_NAME} PUBLIC
  ${geometry_msgs_TARGETS}
  ${nav_msgs_TARGETS}
  nav2_core::nav2_core
  nav2_costmap_2d::nav2_costmap_2d_core
  nav2_ros_common::nav2_ros_common
  nav2_util::nav2_util_core
  pluginlib::pluginlib
  rclcpp::rclcpp
  tf2::tf2)

# Register the plugin description with pluginlib.
pluginlib_export_plugin_description_file(nav2_core workshop_controller.xml)

install(TARGETS ${PROJECT_NAME}
  EXPORT ${PROJECT_NAME}
  ARCHIVE DESTINATION lib
  LIBRARY DESTINATION lib
  RUNTIME DESTINATION bin)
install(DIRECTORY include/ DESTINATION include/${PROJECT_NAME})

ament_export_targets(${PROJECT_NAME})
ament_export_dependencies(geometry_msgs nav2_core nav2_costmap_2d nav2_ros_common
  nav2_util nav_msgs pluginlib rclcpp tf2)
ament_package()
