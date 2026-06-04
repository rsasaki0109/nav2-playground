// Copyright 2026 nav2-playground maintainers
//
// Licensed under the Apache License, Version 2.0.
//
// This file is a contributor template. The implementation deliberately does
// just enough to load through pluginlib and return a valid two-point path.
// Replace `createPlan` with your algorithm; everything else can stay as-is
// while you iterate.

#include "nav2_pg_my_planner/my_planner.hpp"

#include <stdexcept>

#include "pluginlib/class_list_macros.hpp"

namespace nav2_pg_my_planner
{

void MyPlanner::configure(
  const rclcpp_lifecycle::LifecycleNode::WeakPtr & parent,
  std::string name,
  std::shared_ptr<tf2_ros::Buffer> tf,
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
{
  node_ = parent.lock();
  if (!node_) {
    throw std::runtime_error("Failed to lock lifecycle node in MyPlanner::configure");
  }
  name_ = name;
  tf_ = tf;
  costmap_ros_ = costmap_ros;
  logger_ = node_->get_logger();
  clock_ = node_->get_clock();
  RCLCPP_INFO(logger_, "Configured %s (template)", name_.c_str());
}

void MyPlanner::cleanup() {RCLCPP_INFO(logger_, "Cleaning up %s", name_.c_str());}
void MyPlanner::activate() {RCLCPP_INFO(logger_, "Activating %s", name_.c_str());}
void MyPlanner::deactivate() {RCLCPP_INFO(logger_, "Deactivating %s", name_.c_str());}

nav_msgs::msg::Path MyPlanner::createPlan(
  const geometry_msgs::msg::PoseStamped & start,
  const geometry_msgs::msg::PoseStamped & goal,
  std::function<bool()> cancel_checker)
{
  nav_msgs::msg::Path path;
  path.header.frame_id =
    goal.header.frame_id.empty() ? start.header.frame_id : goal.header.frame_id;
  path.header.stamp = clock_ ? clock_->now() : rclcpp::Clock().now();
  if (cancel_checker && cancel_checker()) {
    return path;
  }
  geometry_msgs::msg::PoseStamped start_pose = start;
  geometry_msgs::msg::PoseStamped goal_pose = goal;
  start_pose.header = path.header;
  goal_pose.header = path.header;
  path.poses.push_back(start_pose);
  path.poses.push_back(goal_pose);
  return path;
}

}  // namespace nav2_pg_my_planner

PLUGINLIB_EXPORT_CLASS(nav2_pg_my_planner::MyPlanner, nav2_core::GlobalPlanner)
