// Copyright 2026 nav2-playground maintainers
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.

#include "nav2_pg_straightline_planner/straightline_planner.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "nav2_util/node_utils.hpp"
#include "pluginlib/class_list_macros.hpp"

namespace nav2_pg_straightline_planner
{

void StraightLinePlanner::configure(
  const rclcpp_lifecycle::LifecycleNode::WeakPtr & parent,
  std::string name,
  std::shared_ptr<tf2_ros::Buffer> tf,
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
{
  node_ = parent.lock();
  if (!node_) {
    throw std::runtime_error("Failed to lock lifecycle node in StraightLinePlanner::configure");
  }

  name_ = name;
  tf_ = tf;
  costmap_ros_ = costmap_ros;
  logger_ = node_->get_logger();
  clock_ = node_->get_clock();

  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".interpolation_resolution", rclcpp::ParameterValue(0.05));
  node_->get_parameter(name_ + ".interpolation_resolution", interpolation_resolution_);
  interpolation_resolution_ = std::max(0.01, interpolation_resolution_);

  RCLCPP_INFO(logger_, "Configured %s with interpolation_resolution=%.3f", name_.c_str(),
    interpolation_resolution_);
}

void StraightLinePlanner::cleanup()
{
  RCLCPP_INFO(logger_, "Cleaning up %s", name_.c_str());
}

void StraightLinePlanner::activate()
{
  RCLCPP_INFO(logger_, "Activating %s", name_.c_str());
}

void StraightLinePlanner::deactivate()
{
  RCLCPP_INFO(logger_, "Deactivating %s", name_.c_str());
}

nav_msgs::msg::Path StraightLinePlanner::createPlan(
  const geometry_msgs::msg::PoseStamped & start,
  const geometry_msgs::msg::PoseStamped & goal,
  std::function<bool()> cancel_checker)
{
  nav_msgs::msg::Path path;
  path.header.frame_id =
    goal.header.frame_id.empty() ? start.header.frame_id : goal.header.frame_id;
  path.header.stamp = clock_ ? clock_->now() : rclcpp::Clock().now();

  const double dx = goal.pose.position.x - start.pose.position.x;
  const double dy = goal.pose.position.y - start.pose.position.y;
  const double distance = std::hypot(dx, dy);
  const int steps = std::max(2, static_cast<int>(std::ceil(distance / interpolation_resolution_)));

  path.poses.reserve(static_cast<size_t>(steps + 1));
  for (int i = 0; i <= steps; ++i) {
    if (cancel_checker && cancel_checker()) {
      RCLCPP_INFO(logger_, "Planning canceled for %s", name_.c_str());
      return path;
    }

    const double ratio = static_cast<double>(i) / static_cast<double>(steps);
    geometry_msgs::msg::PoseStamped pose = start;
    pose.header = path.header;
    pose.pose.position.x = start.pose.position.x + ratio * dx;
    pose.pose.position.y = start.pose.position.y + ratio * dy;
    pose.pose.position.z = start.pose.position.z +
      ratio * (goal.pose.position.z - start.pose.position.z);
    pose.pose.orientation = goal.pose.orientation;
    path.poses.push_back(pose);
  }

  return path;
}

}  // namespace nav2_pg_straightline_planner

PLUGINLIB_EXPORT_CLASS(
  nav2_pg_straightline_planner::StraightLinePlanner,
  nav2_core::GlobalPlanner)
