#!/usr/bin/env python3
"""Relay Gazebo controller states to the canonical /joint_states topic."""

import rclpy
from rclpy.node import Node
from sensor_msgs.msg import JointState


class JointStateRelay(Node):
    def __init__(self):
        super().__init__("sim_joint_state_relay")
        self.declare_parameter(
            "input_topic", "/joint_state_broadcaster/joint_states"
        )
        self.declare_parameter("output_topic", "/joint_states")

        input_topic = str(self.get_parameter("input_topic").value)
        output_topic = str(self.get_parameter("output_topic").value)
        self.publisher = self.create_publisher(JointState, output_topic, 10)
        self.subscription = self.create_subscription(
            JointState, input_topic, self.publisher.publish, 10
        )
        self.get_logger().info(
            f"Simulationszustand: {input_topic} -> {output_topic}"
        )


def main(args=None):
    rclpy.init(args=args)
    node = JointStateRelay()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
