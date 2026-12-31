// Copyright (c) 2026, ROSCon DE 2027 Nav2 workshop. BSD-2-Clause license.
//
// Reference solution of the exercise in ../src/carrot_controller.cpp.
// Build it with: colcon build --cmake-args -DUSE_SOLUTION=ON

#include "workshop_controller/carrot_controller.hpp"

#include <algorithm>
#include <cmath>

#include "nav2_core/controller_exceptions.hpp"
#include "nav2_costmap_2d/costmap_filters/filter_values.hpp"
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

  carrot_pub_ = node->create_publisher<geometry_msgs::msg::PoseStamped>("carrot");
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
  nav2_core::GoalChecker * goal_checker, const nav_msgs::msg::Path & transformed_global_plan,
  const geometry_msgs::msg::PoseStamped & global_goal)
{
  if (transformed_global_plan.poses.empty()) {
    throw nav2_core::InvalidPath("CarrotController received an empty plan");
  }
  geometry_msgs::msg::TwistStamped cmd;
  cmd.header.frame_id = costmap_ros_->getBaseFrameID();
  cmd.header.stamp = pose.header.stamp;
  const auto & robot = pose.pose.position;
  const double yaw = tf2::getYaw(pose.pose.orientation);

  // At the goal position but not its heading yet: turn on the spot.
  geometry_msgs::msg::Pose pose_tol;
  geometry_msgs::msg::Twist vel_tol;
  double path_length_tol;
  if (goal_checker->getTolerances(pose_tol, vel_tol, path_length_tol)) {
    const auto & goal = global_goal.pose.position;
    if (std::hypot(goal.x - robot.x, goal.y - robot.y) < pose_tol.position.x) {
      const double error =
        std::remainder(tf2::getYaw(global_goal.pose.orientation) - yaw, 2 * M_PI);
      cmd.twist.angular.z = std::clamp(2.0 * error, -max_angular_vel_, max_angular_vel_);
      return cmd;
    }
  }

  // 1. The carrot: the first pose at least lookahead_dist_ away, else the last.
  auto carrot = transformed_global_plan.poses.back().pose.position;
  for (const auto & p : transformed_global_plan.poses) {
    if (std::hypot(p.pose.position.x - robot.x, p.pose.position.y - robot.y) >= lookahead_dist_) {
      carrot = p.pose.position;
      break;
    }
  }

  // 2. The carrot in the robot frame: x ahead, y to the left.
  const double dx = carrot.x - robot.x;
  const double dy = carrot.y - robot.y;
  const double x = std::cos(yaw) * dx + std::sin(yaw) * dy;
  const double y = -std::sin(yaw) * dx + std::cos(yaw) * dy;
  geometry_msgs::msg::PoseStamped carrot_msg;  // a pose, so Lichtblick can show it
  carrot_msg.header = cmd.header;
  carrot_msg.pose.position.x = x;
  carrot_msg.pose.position.y = y;
  carrot_pub_->publish(carrot_msg);

  // 3. Drive the arc through the carrot. Behind the robot: turn on the spot.
  const double dist = std::hypot(x, y);
  if (x < 0.0) {
    cmd.twist.angular.z = std::copysign(max_angular_vel_, y);
  } else if (dist > 1e-3) {
    const double curvature = 2.0 * y / (dist * dist);
    // Slow down when the carrot is closer than lookahead_dist_ (end of path).
    double linear = speed_limit_ * std::min(1.0, dist / lookahead_dist_);
    // Too tight a turn: slow down so the angular limit holds on the same arc.
    if (std::abs(linear * curvature) > max_angular_vel_) {
      linear = max_angular_vel_ / std::abs(curvature);
    }
    cmd.twist.linear.x = linear;
    cmd.twist.angular.z = linear * curvature;
  }
  return cmd;
}

void CarrotController::setSpeedLimit(const double & speed_limit, const bool & percentage)
{
  if (speed_limit == nav2_costmap_2d::NO_SPEED_LIMIT) {
    speed_limit_ = max_linear_vel_;
  } else if (percentage) {
    speed_limit_ = max_linear_vel_ * speed_limit / 100.0;
  } else {
    speed_limit_ = std::min(speed_limit, max_linear_vel_);
  }
}

}  // namespace workshop_controller

// Makes the class loadable by pluginlib (see workshop_controller.xml).
PLUGINLIB_EXPORT_CLASS(workshop_controller::CarrotController, nav2_core::Controller)
