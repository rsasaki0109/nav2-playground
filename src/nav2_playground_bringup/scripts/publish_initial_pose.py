#!/usr/bin/env python3

# Copyright 2026 nav2-playground maintainers
#
# Licensed under the Apache License, Version 2.0.

import math

import rclpy
from geometry_msgs.msg import PoseWithCovarianceStamped
from rclpy.node import Node


def yaw_to_quaternion(yaw):
    half = yaw * 0.5
    return 0.0, 0.0, math.sin(half), math.cos(half)


class InitialPosePublisher(Node):
    def __init__(self):
        super().__init__("initial_pose_publisher")
        self.declare_parameter("frame_id", "map")
        self.declare_parameter("x", 0.0)
        self.declare_parameter("y", 0.0)
        self.declare_parameter("yaw", 0.0)
        self.declare_parameter("publish_count", 60)
        self.declare_parameter("publish_period_s", 0.2)

        self.frame_id = self.get_parameter("frame_id").value
        self.x = float(self.get_parameter("x").value)
        self.y = float(self.get_parameter("y").value)
        self.yaw = float(self.get_parameter("yaw").value)
        self.publish_count = int(self.get_parameter("publish_count").value)
        self.sent = 0

        period = float(self.get_parameter("publish_period_s").value)
        self.publisher = self.create_publisher(PoseWithCovarianceStamped, "initialpose", 10)
        self.timer = self.create_timer(period, self.publish_pose)

    def publish_pose(self):
        msg = PoseWithCovarianceStamped()
        msg.header.frame_id = self.frame_id
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.pose.pose.position.x = self.x
        msg.pose.pose.position.y = self.y
        qx, qy, qz, qw = yaw_to_quaternion(self.yaw)
        msg.pose.pose.orientation.x = qx
        msg.pose.pose.orientation.y = qy
        msg.pose.pose.orientation.z = qz
        msg.pose.pose.orientation.w = qw
        msg.pose.covariance[0] = 0.25
        msg.pose.covariance[7] = 0.25
        msg.pose.covariance[35] = 0.0685

        self.publisher.publish(msg)
        self.sent += 1
        if self.sent == 1:
            self.get_logger().info("Publishing initial pose for loopback simulator")
        if self.sent >= self.publish_count:
            self.timer.cancel()
            rclpy.shutdown()


def main():
    rclpy.init()
    node = InitialPosePublisher()
    rclpy.spin(node)


if __name__ == "__main__":
    main()

