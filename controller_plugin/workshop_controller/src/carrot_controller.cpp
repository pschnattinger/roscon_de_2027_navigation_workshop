// Copyright (c) 2026, ROSCon DE 2027 Nav2 workshop. BSD-2-Clause license.
//
// The exercise: fill in the TODO blocks. As it is, the plugin builds, loads
// and publishes zero velocity, so the robot stands still.
// Reference: ../solution/carrot_controller.cpp

#include "workshop_controller/carrot_controller.hpp"

#include <algorithm>
#include <cmath>

#include "pluginlib/class_list_macros.hpp"
#include "tf2/utils.hpp"

namespace workshop_controller
{

void CarrotController::configure(
  const nav2::LifecycleNode::WeakPtr & parent, std::string name,
  nav2::TransformBuffer::SharedPtr /*tf*/,
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
{
  node_ = parent;
  plugin_name_ = name;
  costmap_ros_ = costmap_ros;
  auto node = node_.lock();
  logger_ = node->get_logger();

  // Parameters live under the plugin name, e.g. FollowPath.lookahead_dist.
  lookahead_dist_ = node->declare_or_get_parameter(plugin_name_ + ".lookahead_dist", 0.6);
  max_linear_vel_ = node->declare_or_get_parameter(plugin_name_ + ".max_linear_vel", 0.3);
  max_angular_vel_ = node->declare_or_get_parameter(plugin_name_ + ".max_angular_vel", 1.0);
  speed_limit_ = max_linear_vel_;

  carrot_pub_ = node->create_publisher<geometry_msgs::msg::PointStamped>("carrot");
  RCLCPP_INFO(logger_, "Configured %s (lookahead %.2f m)", plugin_name_.c_str(), lookahead_dist_);
}

void CarrotController::cleanup() { carrot_pub_.reset(); }

void CarrotController::activate() { carrot_pub_->on_activate(); }

void CarrotController::deactivate() { carrot_pub_->on_deactivate(); }

void CarrotController::newPathReceived(const nav_msgs::msg::Path & raw_global_path)
{
  RCLCPP_DEBUG(logger_, "New path with %zu poses", raw_global_path.poses.size());
}

geometry_msgs::msg::TwistStamped CarrotController::computeVelocityCommands(
  const geometry_msgs::msg::PoseStamped & pose, const geometry_msgs::msg::Twist & /*velocity*/,
  nav2_core::GoalChecker * /*goal_checker*/, const nav_msgs::msg::Path & transformed_global_plan,
  const geometry_msgs::msg::PoseStamped & /*global_goal*/)
{
  // The controller server hands over the plan in the odom frame, already
  // pruned to the part ahead of the robot. `pose` is the robot, also in odom.
  (void)pose;
  (void)transformed_global_plan;

  // TODO(exercise) 1: find the carrot, the first plan pose at least
  //   lookahead_dist_ away from the robot (or the last pose of the plan).

  // TODO(exercise) 2: express the carrot in the robot frame (x ahead, y left):
  //   rotate (carrot - robot) by -yaw. tf2::getYaw(pose.pose.orientation).
  //   Publish it on carrot_pub_ to see it in Lichtblick.

  // TODO(exercise) 3: arc through the carrot: curvature = 2 * y / (x^2 + y^2).
  //   linear = speed_limit_, angular = linear * curvature, clamp angular to
  //   max_angular_vel_. If the carrot is behind (x < 0), turn on the spot.

  geometry_msgs::msg::TwistStamped cmd;
  cmd.header.frame_id = costmap_ros_->getBaseFrameID();
  cmd.header.stamp = pose.header.stamp;
  return cmd;
}

void CarrotController::setSpeedLimit(const double & speed_limit, const bool & percentage)
{
  // TODO(exercise) 4: speed_limit is in m/s, or in % of max_linear_vel_ when
  //   percentage is true. 0 (nav2_costmap_2d::NO_SPEED_LIMIT) means no limit.
  (void)speed_limit;
  (void)percentage;
}

}  // namespace workshop_controller

// Makes the class loadable by pluginlib (see workshop_controller.xml).
PLUGINLIB_EXPORT_CLASS(workshop_controller::CarrotController, nav2_core::Controller)
