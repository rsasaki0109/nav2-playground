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

#include "nav2_pg_pure_pursuit_controller/pure_pursuit_controller.hpp"

#include <algorithm>
#include <cmath>
#include <stdexcept>

#include "nav2_util/node_utils.hpp"
#include "pluginlib/class_list_macros.hpp"
#include "tf2/utils.h"

namespace nav2_pg_pure_pursuit_controller
{

void PurePursuitController::configure(
  const rclcpp_lifecycle::LifecycleNode::WeakPtr & parent,
  std::string name,
  std::shared_ptr<tf2_ros::Buffer> tf,
  std::shared_ptr<nav2_costmap_2d::Costmap2DROS> costmap_ros)
{
  node_ = parent.lock();
  if (!node_) {
    throw std::runtime_error("Failed to lock lifecycle node in PurePursuitController::configure");
  }

  name_ = name;
  tf_ = tf;
  costmap_ros_ = costmap_ros;
  logger_ = node_->get_logger();
  clock_ = node_->get_clock();

  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".desired_linear_vel", rclcpp::ParameterValue(0.25));
  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".lookahead_dist", rclcpp::ParameterValue(0.6));
  nav2_util::declare_parameter_if_not_declared(
    node_, name_ + ".max_angular_vel", rclcpp::ParameterValue(1.2));

  node_->get_parameter(name_ + ".desired_linear_vel", desired_linear_vel_);
  node_->get_parameter(name_ + ".lookahead_dist", lookahead_dist_);
  node_->get_parameter(name_ + ".max_angular_vel", max_angular_vel_);
  speed_limit_ = desired_linear_vel_;

  RCLCPP_INFO(logger_, "Configured %s", name_.c_str());
}

void PurePursuitController::cleanup()
{
  global_plan_.poses.clear();
  RCLCPP_INFO(logger_, "Cleaning up %s", name_.c_str());
}

void PurePursuitController::activate()
{
  RCLCPP_INFO(logger_, "Activating %s", name_.c_str());
}

void PurePursuitController::deactivate()
{
  RCLCPP_INFO(logger_, "Deactivating %s", name_.c_str());
}

void PurePursuitController::setPlan(const nav_msgs::msg::Path & path)
{
  global_plan_ = path;
}

geometry_msgs::msg::TwistStamped PurePursuitController::computeVelocityCommands(
  const geometry_msgs::msg::PoseStamped & pose,
  const geometry_msgs::msg::Twist & /* velocity */,
  nav2_core::GoalChecker * /* goal_checker */)
{
  if (global_plan_.poses.empty()) {
    throw std::runtime_error("PurePursuitController received an empty plan");
  }

  geometry_msgs::msg::PoseStamped target = global_plan_.poses.back();
  for (const auto & candidate : global_plan_.poses) {
    const double dx = candidate.pose.position.x - pose.pose.position.x;
    const double dy = candidate.pose.position.y - pose.pose.position.y;
    if (std::hypot(dx, dy) >= lookahead_dist_) {
      target = candidate;
      break;
    }
  }

  const double dx = target.pose.position.x - pose.pose.position.x;
  const double dy = target.pose.position.y - pose.pose.position.y;
  const double distance_to_target = std::hypot(dx, dy);
  const double heading = std::atan2(dy, dx);
  const double yaw = tf2::getYaw(pose.pose.orientation);
  const double heading_error = normalizeAngle(heading - yaw);

  geometry_msgs::msg::TwistStamped cmd;
  cmd.header.stamp = clock_ ? clock_->now() : rclcpp::Clock().now();
  cmd.header.frame_id = pose.header.frame_id;
  cmd.twist.linear.x = std::min(desired_linear_vel_, speed_limit_);
  if (distance_to_target < lookahead_dist_) {
    cmd.twist.linear.x *= std::max(0.2, distance_to_target / lookahead_dist_);
  }
  cmd.twist.angular.z =
    std::clamp(2.0 * heading_error, -max_angular_vel_, max_angular_vel_);
  return cmd;
}

void PurePursuitController::setSpeedLimit(const double & speed_limit, const bool & percentage)
{
  if (percentage) {
    speed_limit_ =
      desired_linear_vel_ * std::clamp(speed_limit, 0.0, 100.0) / 100.0;
  } else {
    speed_limit_ = std::max(0.0, speed_limit);
  }
}

double PurePursuitController::normalizeAngle(double angle)
{
  while (angle > M_PI) {
    angle -= 2.0 * M_PI;
  }
  while (angle < -M_PI) {
    angle += 2.0 * M_PI;
  }
  return angle;
}

}  // namespace nav2_pg_pure_pursuit_controller

PLUGINLIB_EXPORT_CLASS(
  nav2_pg_pure_pursuit_controller::PurePursuitController,
  nav2_core::Controller)
