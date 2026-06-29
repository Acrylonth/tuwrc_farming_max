#!/usr/bin/env python3
"""Qt panel for commanding three physical motors through one ROS action."""

from __future__ import annotations

import sys

import rclpy
from control_msgs.action import FollowJointTrajectory
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtWidgets import (
    QApplication,
    QGridLayout,
    QLabel,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)
from rclpy.action import ActionClient
from rclpy.node import Node
from sensor_msgs.msg import JointState
from trajectory_msgs.msg import JointTrajectoryPoint


JOINT_NAMES = ["motor_joint_1", "motor_joint_2", "motor_joint_3"]


class HardwareSliderNode(Node):
    def __init__(self):
        super().__init__("three_motor_hardware_slider")
        self.declare_parameter(
            "action_name", "/real_motor_controller/follow_joint_trajectory"
        )
        self.declare_parameter("joint_names", JOINT_NAMES)
        self.declare_parameter("move_duration", 1.0)

        self.joint_names = list(self.get_parameter("joint_names").value)
        self.move_duration = float(self.get_parameter("move_duration").value)
        self.actual_angles = {name: 0.0 for name in self.joint_names}
        self.received_joints: set[str] = set()
        self.status_text = "Warte auf Motorcontroller ..."

        self.client = ActionClient(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("action_name").value),
        )
        self.create_subscription(
            JointState, "/joint_states", self._joint_state_callback, 10
        )

    def _joint_state_callback(self, message: JointState):
        for name in self.joint_names:
            if name not in message.name:
                continue
            index = message.name.index(name)
            if index < len(message.position):
                self.actual_angles[name] = float(message.position[index])
                self.received_joints.add(name)

    def controller_ready(self) -> bool:
        return self.client.server_is_ready()

    def send_targets(self, targets: list[float]):
        if not self.controller_ready():
            self.status_text = "Motorcontroller nicht erreichbar"
            return
        if len(targets) != 3:
            self.status_text = "Interner Fehler: genau 3 Ziele erforderlich"
            return

        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = list(self.joint_names)
        point = JointTrajectoryPoint()
        point.positions = [float(value) for value in targets]
        seconds = max(0.1, self.move_duration)
        point.time_from_start.sec = int(seconds)
        point.time_from_start.nanosec = int((seconds - int(seconds)) * 1e9)
        goal.trajectory.points = [point]

        self.status_text = f"Sende Ziele {[round(v, 3) for v in targets]} ..."
        future = self.client.send_goal_async(goal)
        future.add_done_callback(self._goal_response_callback)

    def _goal_response_callback(self, future):
        try:
            goal_handle = future.result()
        except Exception as error:
            self.status_text = f"Senden fehlgeschlagen: {error}"
            return
        if not goal_handle.accepted:
            self.status_text = "Ziel vom Motortreiber abgelehnt"
            return
        self.status_text = "Motoren fahren ..."
        result_future = goal_handle.get_result_async()
        result_future.add_done_callback(self._result_callback)

    def _result_callback(self, future):
        try:
            result = future.result().result
        except Exception as error:
            self.status_text = f"Ausführung fehlgeschlagen: {error}"
            return
        if result.error_code == FollowJointTrajectory.Result.SUCCESSFUL:
            self.status_text = "Ziel erreicht"
        else:
            self.status_text = (
                f"Motorfehler {result.error_code}: {result.error_string}"
            )


class HardwareSliderWindow(QWidget):
    SCALE = 1000

    def __init__(self, node: HardwareSliderNode):
        super().__init__()
        self.node = node
        self.setWindowTitle("Drei echte Motoren + RViz")
        self.setMinimumWidth(600)
        self.sliders: list[QSlider] = []
        self.target_labels: list[QLabel] = []
        self.actual_labels: list[QLabel] = []

        info = QLabel(
            "Drei ST3215 auf einem seriellen Bus, Standard-IDs 1, 2, 3.\n"
            "Beim Loslassen eines Reglers werden alle drei Sollwerte gesendet.\n"
            "RViz folgt den gemessenen Ist-Positionen."
        )

        grid = QGridLayout()
        grid.addWidget(QLabel("Gelenk"), 0, 0)
        grid.addWidget(QLabel("Regler"), 0, 1)
        grid.addWidget(QLabel("Sollwert"), 0, 2)
        grid.addWidget(QLabel("Istwert"), 0, 3)

        for row, joint_name in enumerate(self.node.joint_names, start=1):
            name_label = QLabel(joint_name)
            target_label = QLabel("+0.000 rad")
            actual_label = QLabel("noch kein Messwert")
            slider = QSlider(Qt.Horizontal)
            slider.setRange(-self.SCALE, self.SCALE)
            slider.setValue(0)
            slider.setTracking(False)
            slider.setTickPosition(QSlider.TicksBelow)
            slider.setTickInterval(250)
            index = row - 1
            slider.valueChanged.connect(
                lambda _value, i=index: self._target_changed(i)
            )
            slider.sliderReleased.connect(self._send_all_targets)

            self.sliders.append(slider)
            self.target_labels.append(target_label)
            self.actual_labels.append(actual_label)
            grid.addWidget(name_label, row, 0)
            grid.addWidget(slider, row, 1)
            grid.addWidget(target_label, row, 2)
            grid.addWidget(actual_label, row, 3)

        self.zero_button = QPushButton("Alle auf 0 rad fahren")
        self.zero_button.clicked.connect(self._send_zero)
        self.status_label = QLabel(self.node.status_text)

        layout = QVBoxLayout()
        layout.addWidget(info)
        layout.addLayout(grid)
        layout.addWidget(self.zero_button)
        layout.addWidget(self.status_label)
        self.setLayout(layout)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._update)
        self.timer.start(20)

    def targets(self) -> list[float]:
        return [slider.value() / self.SCALE for slider in self.sliders]

    def _target_changed(self, index: int):
        value = self.sliders[index].value() / self.SCALE
        self.target_labels[index].setText(f"{value:+.3f} rad")

    def _send_all_targets(self):
        self.node.send_targets(self.targets())

    def _send_zero(self):
        for slider in self.sliders:
            slider.setValue(0)
        self.node.send_targets([0.0, 0.0, 0.0])

    def _update(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)
        for index, joint_name in enumerate(self.node.joint_names):
            if joint_name in self.node.received_joints:
                self.actual_labels[index].setText(
                    f"{self.node.actual_angles[joint_name]:+.3f} rad"
                )

        ready = self.node.controller_ready()
        for slider in self.sliders:
            slider.setEnabled(ready)
        self.zero_button.setEnabled(ready)
        if ready and self.node.status_text == "Warte auf Motorcontroller ...":
            self.node.status_text = "Motorcontroller bereit"
        self.status_label.setText(self.node.status_text)


def main(args=None):
    rclpy.init(args=args)
    node = HardwareSliderNode()
    app = QApplication(sys.argv)
    window = HardwareSliderWindow(node)
    window.show()
    try:
        exit_code = app.exec_()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    raise SystemExit(exit_code)


if __name__ == "__main__":
    main()
