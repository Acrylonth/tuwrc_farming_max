#!/usr/bin/env python3
"""FollowJointTrajectory action server for one ST3215 serial servo."""

from __future__ import annotations

import glob
import math
import sys
import threading
import time
from pathlib import Path

import rclpy
from control_msgs.action import FollowJointTrajectory
from rclpy.action import ActionServer, CancelResponse, GoalResponse
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState


STEPS_PER_REVOLUTION = 4096.0
STEPS_PER_RADIAN = STEPS_PER_REVOLUTION / (2.0 * math.pi)


def _import_st3215():
    try:
        from st3215 import ST3215
        return ST3215
    except ImportError:
        fallback = Path.home() / "libs" / "python-st3215"
        if fallback.is_dir():
            sys.path.insert(0, str(fallback))
            from st3215 import ST3215
            return ST3215
        raise


ST3215 = _import_st3215()


class ST3215TrajectoryController(Node):
    def __init__(self):
        super().__init__("st3215_trajectory_controller")

        self.declare_parameter("port", "")
        self.declare_parameter("servo_id", 1)
        self.declare_parameter("joint_name", "motor_joint")
        self.declare_parameter("publish_rate_hz", 30.0)
        self.declare_parameter("max_relative_angle", 1.0)
        self.declare_parameter("max_speed_steps_s", 800)
        self.declare_parameter("acceleration", 30)
        self.declare_parameter("disable_torque_on_shutdown", True)

        self.port = self._resolve_port(str(self.get_parameter("port").value))
        self.servo_id = int(self.get_parameter("servo_id").value)
        self.joint_name = str(self.get_parameter("joint_name").value)
        self.max_relative_angle = float(
            self.get_parameter("max_relative_angle").value
        )
        self.max_speed = int(self.get_parameter("max_speed_steps_s").value)
        self.acceleration = int(self.get_parameter("acceleration").value)
        self.disable_on_shutdown = bool(
            self.get_parameter("disable_torque_on_shutdown").value
        )
        self.io_lock = threading.Lock()

        self.servo = ST3215(self.port)
        with self.io_lock:
            responsive = self.servo.PingServo(self.servo_id)
        if not responsive:
            raise RuntimeError(
                f"Servo ID {self.servo_id} antwortet nicht auf {self.port}"
            )

        with self.io_lock:
            initial_steps = self.servo.ReadPosition(self.servo_id)
        if initial_steps is None:
            raise RuntimeError("Startposition des Servos konnte nicht gelesen werden")
        self.zero_steps = int(initial_steps)
        self.last_position = 0.0
        available_angle = min(
            self.zero_steps / STEPS_PER_RADIAN,
            (4095 - self.zero_steps) / STEPS_PER_RADIAN,
        )
        self.max_relative_angle = min(self.max_relative_angle, available_angle)
        if self.max_relative_angle < 0.15:
            suggested_jog = 800 if self.zero_steps < 2048 else -800
            raise RuntimeError(
                f"Servo steht bei {self.zero_steps} Schritten und damit zu nah "
                "an der Positionsgrenze 0/4095. Zuerst kontrolliert Richtung "
                f"Mitte bewegen, z. B.: python3 /home/max/motor_control.py "
                f"--port {self.port} --id {self.servo_id} --jog {suggested_jog}"
            )

        with self.io_lock:
            self.servo.StartServo(self.servo_id)
            self.servo.SetMode(self.servo_id, 0)
            self.servo.SetAcceleration(self.servo_id, self.acceleration)
            self.servo.SetSpeed(self.servo_id, min(300, self.max_speed))

        self.joint_pub = self.create_publisher(JointState, "joint_states", 10)
        rate = float(self.get_parameter("publish_rate_hz").value)
        self.create_timer(1.0 / rate, self._publish_joint_state)

        self.action_server = ActionServer(
            self,
            FollowJointTrajectory,
            "/st3215_controller/follow_joint_trajectory",
            execute_callback=self._execute,
            goal_callback=self._goal_callback,
            cancel_callback=self._cancel_callback,
        )

        self.get_logger().info(
            f"ST3215 bereit: port={self.port}, id={self.servo_id}, "
            f"Nullpunkt={self.zero_steps} Schritte, "
            f"Arbeitsbereich=±{self.max_relative_angle:.3f} rad"
        )

    @staticmethod
    def _resolve_port(configured: str) -> str:
        if configured:
            return configured
        candidates = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
        if not candidates:
            raise RuntimeError(
                "Kein serieller USB-Port gefunden; Parameter 'port' setzen"
            )
        return candidates[0]

    def _goal_callback(self, goal_request):
        names = list(goal_request.trajectory.joint_names)
        if names != [self.joint_name]:
            self.get_logger().error(
                f"Erwartetes Gelenk [{self.joint_name}], erhalten: {names}"
            )
            return GoalResponse.REJECT
        if not goal_request.trajectory.points:
            return GoalResponse.REJECT
        for point in goal_request.trajectory.points:
            if len(point.positions) != 1:
                return GoalResponse.REJECT
            if abs(point.positions[0]) > self.max_relative_angle:
                self.get_logger().error(
                    f"Ziel {point.positions[0]:.3f} rad überschreitet "
                    f"±{self.max_relative_angle:.3f} rad"
                )
                return GoalResponse.REJECT
        return GoalResponse.ACCEPT

    @staticmethod
    def _cancel_callback(_goal_handle):
        return CancelResponse.ACCEPT

    def _steps_to_angle(self, steps: int) -> float:
        return (steps - self.zero_steps) / STEPS_PER_RADIAN

    def _angle_to_steps(self, angle: float) -> int:
        relative = max(
            -self.max_relative_angle, min(self.max_relative_angle, angle)
        )
        return max(
            0,
            min(4095, int(round(self.zero_steps + relative * STEPS_PER_RADIAN))),
        )

    def _read_angle(self) -> float:
        with self.io_lock:
            steps = self.servo.ReadPosition(self.servo_id)
        if steps is not None:
            self.last_position = self._steps_to_angle(int(steps))
        return self.last_position

    def _publish_joint_state(self):
        msg = JointState()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.name = [self.joint_name]
        msg.position = [self._read_angle()]
        self.joint_pub.publish(msg)

    @staticmethod
    def _seconds(duration) -> float:
        return float(duration.sec) + float(duration.nanosec) / 1e9

    def _execute(self, goal_handle):
        trajectory = goal_handle.request.trajectory
        result = FollowJointTrajectory.Result()
        feedback = FollowJointTrajectory.Feedback()
        feedback.joint_names = [self.joint_name]
        start_time = time.monotonic()
        previous_time = 0.0
        previous_angle = self._read_angle()

        with self.io_lock:
            self.servo.StartServo(self.servo_id)
            self.servo.SetMode(self.servo_id, 0)

        try:
            for point in trajectory.points:
                if goal_handle.is_cancel_requested:
                    with self.io_lock:
                        self.servo.StopServo(self.servo_id)
                    goal_handle.canceled()
                    result.error_code = FollowJointTrajectory.Result.SUCCESSFUL
                    result.error_string = "Trajectory canceled; torque disabled"
                    return result

                target_angle = float(point.positions[0])
                target_time = self._seconds(point.time_from_start)
                segment_time = max(0.05, target_time - previous_time)
                distance_steps = abs(
                    self._angle_to_steps(target_angle)
                    - self._angle_to_steps(previous_angle)
                )
                speed = max(
                    20,
                    min(self.max_speed, int(distance_steps / segment_time)),
                )
                with self.io_lock:
                    self.servo.SetAcceleration(self.servo_id, self.acceleration)
                    self.servo.SetSpeed(self.servo_id, speed)
                    write_result = self.servo.WritePosition(
                        self.servo_id, self._angle_to_steps(target_angle)
                    )
                if write_result is None:
                    raise RuntimeError("Servo-Zielposition konnte nicht geschrieben werden")

                remaining = target_time - (time.monotonic() - start_time)
                while remaining > 0.0:
                    if goal_handle.is_cancel_requested:
                        with self.io_lock:
                            self.servo.StopServo(self.servo_id)
                        goal_handle.canceled()
                        result.error_code = FollowJointTrajectory.Result.SUCCESSFUL
                        result.error_string = "Trajectory canceled; torque disabled"
                        return result
                    actual = self._read_angle()
                    feedback.header.stamp = self.get_clock().now().to_msg()
                    feedback.desired.positions = [target_angle]
                    feedback.actual.positions = [actual]
                    feedback.error.positions = [target_angle - actual]
                    goal_handle.publish_feedback(feedback)
                    time.sleep(min(0.02, remaining))
                    remaining = target_time - (time.monotonic() - start_time)

                previous_time = target_time
                previous_angle = target_angle

            final_target = float(trajectory.points[-1].positions[0])
            actual = self._read_angle()
            if abs(final_target - actual) > 0.08:
                result.error_code = FollowJointTrajectory.Result.GOAL_TOLERANCE_VIOLATED
                result.error_string = (
                    f"Zielabweichung zu groß: Ziel={final_target:.3f}, "
                    f"Ist={actual:.3f} rad"
                )
                goal_handle.abort()
                return result

            result.error_code = FollowJointTrajectory.Result.SUCCESSFUL
            goal_handle.succeed()
            return result
        except Exception as exc:
            with self.io_lock:
                self.servo.StopServo(self.servo_id)
            result.error_code = FollowJointTrajectory.Result.INVALID_GOAL
            result.error_string = str(exc)
            goal_handle.abort()
            return result

    def destroy_node(self):
        try:
            with self.io_lock:
                if self.disable_on_shutdown:
                    self.servo.StopServo(self.servo_id)
                self.servo.portHandler.closePort()
        except Exception:
            pass
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = None
    try:
        node = ST3215TrajectoryController()
        executor = MultiThreadedExecutor(num_threads=2)
        executor.add_node(node)
        executor.spin()
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(f"ST3215 controller failed: {exc}", file=sys.stderr)
        raise
    finally:
        if node is not None:
            node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
