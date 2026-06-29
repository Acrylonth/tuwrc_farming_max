#!/usr/bin/env python3
"""Forward one three-joint trajectory to real and simulated controllers."""

from __future__ import annotations

import rclpy
from control_msgs.action import FollowJointTrajectory
from rclpy.action import (
    ActionClient,
    ActionServer,
    CancelResponse,
    GoalResponse,
)
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node


SUCCESS = FollowJointTrajectory.Result.SUCCESSFUL
JOINT_NAMES = ["motor_joint_1", "motor_joint_2", "motor_joint_3"]


class TrajectoryMirror(Node):
    def __init__(self):
        super().__init__("trajectory_mirror")
        self.declare_parameter(
            "input_action", "/motor_controller/follow_joint_trajectory"
        )
        self.declare_parameter(
            "real_action", "/real_motor_controller/follow_joint_trajectory"
        )
        self.declare_parameter(
            "sim_action", "/sim_motor_controller/follow_joint_trajectory"
        )
        self.declare_parameter("joint_names", JOINT_NAMES)

        self.joint_names = list(self.get_parameter("joint_names").value)
        callback_group = ReentrantCallbackGroup()

        self.real_client = ActionClient(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("real_action").value),
            callback_group=callback_group,
        )
        self.sim_client = ActionClient(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("sim_action").value),
            callback_group=callback_group,
        )
        self.server = ActionServer(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("input_action").value),
            goal_callback=self.accept_goal,
            cancel_callback=self.accept_cancel,
            execute_callback=self.execute,
            callback_group=callback_group,
        )
        self.get_logger().info(
            "Spiegelcontroller wartet auf echten und simulierten Controller"
        )

    def accept_goal(self, request):
        if list(request.trajectory.joint_names) != self.joint_names:
            return GoalResponse.REJECT
        if not request.trajectory.points:
            return GoalResponse.REJECT
        if any(len(point.positions) != 3 for point in request.trajectory.points):
            return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    @staticmethod
    def accept_cancel(_goal_handle):
        return CancelResponse.ACCEPT

    async def execute(self, goal_handle):
        result = FollowJointTrajectory.Result()

        if not self.real_client.wait_for_server(timeout_sec=5.0):
            result.error_code = FollowJointTrajectory.Result.INVALID_GOAL
            result.error_string = "Echter Controller ist nicht erreichbar"
            goal_handle.abort()
            return result
        if not self.sim_client.wait_for_server(timeout_sec=5.0):
            result.error_code = FollowJointTrajectory.Result.INVALID_GOAL
            result.error_string = "Gazebo-Controller ist nicht erreichbar"
            goal_handle.abort()
            return result

        real_future = self.real_client.send_goal_async(goal_handle.request)
        sim_future = self.sim_client.send_goal_async(goal_handle.request)
        real_goal = await real_future
        sim_goal = await sim_future

        if not real_goal.accepted or not sim_goal.accepted:
            if real_goal.accepted:
                await real_goal.cancel_goal_async()
            if sim_goal.accepted:
                await sim_goal.cancel_goal_async()
            result.error_code = FollowJointTrajectory.Result.INVALID_GOAL
            result.error_string = "Mindestens ein Ziel wurde abgelehnt"
            goal_handle.abort()
            return result

        real_result_response = await real_goal.get_result_async()
        sim_result_response = await sim_goal.get_result_async()
        real_result = real_result_response.result
        sim_result = sim_result_response.result
        if real_result.error_code != SUCCESS or sim_result.error_code != SUCCESS:
            result.error_code = FollowJointTrajectory.Result.GOAL_TOLERANCE_VIOLATED
            result.error_string = (
                f"real={real_result.error_code}, sim={sim_result.error_code}"
            )
            goal_handle.abort()
            return result

        result.error_code = SUCCESS
        goal_handle.succeed()
        return result


def main(args=None):
    rclpy.init(args=args)
    node = TrajectoryMirror()
    executor = MultiThreadedExecutor(num_threads=4)
    executor.add_node(node)
    try:
        executor.spin()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
