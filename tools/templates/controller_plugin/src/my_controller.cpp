// Copyright 2026 nav2-playground maintainers
//
// Licensed under the Apache License, Version 2.0.
//
// This file is a contributor template. The implementation deliberately does
// just enough to load through pluginlib and emit a tiny forward velocity
// toward the path tip. Replace `computeVelocityCommands` with your control
// rule; the lifecycle plumbing can stay as-is.

#include "nav2_pg_my_controller/my_controller.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "nav2_util/node_utils.hpp"
#include "pluginlib/class_list_macros.hpp"
#include "tf2/utils.h"

namespace nav2_pg_my_controller
{

void MyController::configure(
  const rclcpp_lifecycle::LifecycleNode::WeakPtr & parent,
  std::string name,
  std::shared_ptr<tf2_ros::Buffer> tf,
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
{
  node_ = parent.lock();
  if (!node_) {
    throw std::runtime_error("Failed to lock lifecycle node in MyController::configure");
  }
  name_ = name;
  tf_ = tf;
  costmap_ros_ = costmap_ros;
  logger_ = node_->get_logger();
  clock_ = node_->get_clock();

  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".desired_linear_vel", rclcpp::ParameterValue(0.25));
  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".max_angular_vel", rclcpp::ParameterValue(1.0));
  node_->get_parameter(name_ + ".desired_linear_vel", desired_linear_vel_);
  node_->get_parameter(name_ + ".max_angular_vel", max_angular_vel_);
  speed_limit_ = desired_linear_vel_;
  RCLCPP_INFO(logger_, "Configured %s (template)", name_.c_str());
}

void MyController::cleanup()
{
  global_plan_.poses.clear();
  RCLCPP_INFO(logger_, "Cleaning up %s", name_.c_str());
}

void MyController::activate() {RCLCPP_INFO(logger_, "Activating %s", name_.c_str());}
void MyController::deactivate() {RCLCPP_INFO(logger_, "Deactivating %s", name_.c_str());}

void MyController::setPlan(const nav_msgs::msg::Path & path)
{
  global_plan_ = path;
}

geometry_msgs::msg::TwistStamped MyController::computeVelocityCommands(
  const geometry_msgs::msg::PoseStamped & pose,
  const geometry_msgs::msg::Twist & /* velocity */,
  nav2_core::GoalChecker * /* goal_checker */)
{
  if (global_plan_.poses.empty()) {
    throw std::runtime_error("MyController received an empty plan");
  }
  const auto & target = global_plan_.poses.back();
  const double dx = target.pose.position.x - pose.pose.position.x;
  const double dy = target.pose.position.y - pose.pose.position.y;
  const double heading_to_target = std::atan2(dy, dx);
  const double yaw = tf2::getYaw(pose.pose.orientation);
  const double heading_error =
    std::atan2(std::sin(heading_to_target - yaw), std::cos(heading_to_target - yaw));

  geometry_msgs::msg::TwistStamped cmd;
  cmd.header.stamp = clock_ ? clock_->now() : rclcpp::Clock().now();
  cmd.header.frame_id = pose.header.frame_id;
  cmd.twist.linear.x = std::min(desired_linear_vel_, speed_limit_);
  cmd.twist.angular.z = std::clamp(2.0 * heading_error, -max_angular_vel_, max_angular_vel_);
  return cmd;
}

void MyController::setSpeedLimit(const double & speed_limit, const bool & percentage)
{
  if (percentage) {
    speed_limit_ = desired_linear_vel_ * std::clamp(speed_limit, 0.0, 100.0) / 100.0;
  } else {
    speed_limit_ = std::max(0.0, speed_limit);
  }
}

}  // namespace nav2_pg_my_controller

PLUGINLIB_EXPORT_CLASS(nav2_pg_my_controller::MyController, nav2_core::Controller)
