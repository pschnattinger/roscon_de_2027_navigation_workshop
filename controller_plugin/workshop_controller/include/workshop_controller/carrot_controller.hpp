// Copyright (c) 2026, ROSCon DE 2027 Nav2 workshop. BSD-2-Clause license.

#ifndef WORKSHOP_CONTROLLER__CARROT_CONTROLLER_HPP_
#define WORKSHOP_CONTROLLER__CARROT_CONTROLLER_HPP_

#include <memory>
#include <string>

#include "geometry_msgs/msg/point_stamped.hpp"
#include "nav2_core/controller.hpp"
#include "nav2_ros_common/lifecycle_node.hpp"

namespace workshop_controller
{

/**
 * A minimal Nav2 controller: pick a "carrot" point lookahead_dist ahead on
 * the path and drive along the circular arc that reaches it.
 *
 * The controller server calls configure() once, activate() / deactivate()
 * with the lifecycle, and computeVelocityCommands() every control cycle.
 */
class CarrotController : public nav2_core::Controller
{
public:
  CarrotController() = default;
  ~CarrotController() override = default;

  void configure(
    const nav2::LifecycleNode::WeakPtr & parent, std::string name,
    nav2::TransformBuffer::SharedPtr tf,
    std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros) override;
  void cleanup() override;
  void activate() override;
  void deactivate() override;

  void newPathReceived(const nav_msgs::msg::Path & raw_global_path) override;

  geometry_msgs::msg::TwistStamped computeVelocityCommands(
    const geometry_msgs::msg::PoseStamped & pose, const geometry_msgs::msg::Twist & velocity,
    nav2_core::GoalChecker * goal_checker, const nav_msgs::msg::Path & transformed_global_plan,
    const geometry_msgs::msg::PoseStamped & global_goal) override;

  void setSpeedLimit(const double & speed_limit, const bool & percentage) override;

protected:
  nav2::LifecycleNode::WeakPtr node_;
  std::string plugin_name_;
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros_;
  rclcpp::Logger logger_{rclcpp::get_logger("CarrotController")};

  // Parameters, read in configure() as <plugin_name>.<parameter>.
  double lookahead_dist_{0.6};
  double max_linear_vel_{0.3};
  double max_angular_vel_{1.0};

  // Linear velocity limit after setSpeedLimit() (speed filter zones).
  double speed_limit_{0.3};

  // The carrot point, published for Lichtblick / RViz.
  nav2::Publisher<geometry_msgs::msg::PointStamped>::SharedPtr carrot_pub_;
};

}  // namespace workshop_controller

#endif  // WORKSHOP_CONTROLLER__CARROT_CONTROLLER_HPP_
