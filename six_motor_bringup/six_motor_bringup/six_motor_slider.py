#!/usr/bin/env python3
"""Qt sliders for six calibrated ST3215 servos."""

from __future__ import annotations

import math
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
from std_msgs.msg import Int32MultiArray
from trajectory_msgs.msg import JointTrajectoryPoint

from six_motor_driver.cyclic_calibration import CyclicJointCalibration


class SixMotorSliderNode(Node):
    def __init__(self):
        super().__init__("six_motor_slider")
        self.declare_parameter(
            "names", [f"servo_{index}" for index in range(1, 7)]
        )
        self.declare_parameter("servo_ids", [1, 2, 3, 4, 5, 6])
        self.declare_parameter("lower_limits_steps", [0] * 6)
        self.declare_parameter("upper_limits_steps", [4095] * 6)
        self.declare_parameter("zero_positions_steps", [2048] * 6)
        self.declare_parameter("directions", [1] * 6)
        self.declare_parameter(
            "action_name",
            "/six_motor_controller/follow_joint_trajectory",
        )
        self.declare_parameter("move_duration", 1.5)

        self.names = [str(value) for value in self.get_parameter("names").value]
        self.servo_ids = [
            int(value) for value in self.get_parameter("servo_ids").value
        ]
        lower = list(self.get_parameter("lower_limits_steps").value)
        upper = list(self.get_parameter("upper_limits_steps").value)
        zero = list(self.get_parameter("zero_positions_steps").value)
        directions = list(self.get_parameter("directions").value)
        if any(
            len(values) != 6
            for values in (
                self.names,
                self.servo_ids,
                lower,
                upper,
                zero,
                directions,
            )
        ):
            raise RuntimeError("Kalibrierung muss genau sechs Gelenke enthalten")
        self.calibrations = [
            CyclicJointCalibration(a, b, c, d)
            for a, b, c, d in zip(lower, upper, zero, directions)
        ]
        self.slider_bounds = [
            self._slider_bounds(calibration)
            for calibration in self.calibrations
        ]
        self.duration = float(self.get_parameter("move_duration").value)
        self.actual = {name: 0.0 for name in self.names}
        self.actual_steps = [-1] * 6
        self.received_steps = False
        self.received: set[str] = set()
        self.active = [True] * 6
        self.received_active_mask = False
        self.status = "Warte auf den Sechs-Motor-Controller ..."
        self.client = ActionClient(
            self,
            FollowJointTrajectory,
            str(self.get_parameter("action_name").value),
        )
        self.create_subscription(
            JointState, "/joint_states", self.on_joint_state, 10
        )
        self.create_subscription(
            Int32MultiArray,
            "/six_motor/active_mask",
            self.on_active_mask,
            10,
        )
        self.create_subscription(
            Int32MultiArray,
            "/six_motor/positions_steps",
            self.on_positions_steps,
            10,
        )

    @staticmethod
    def _slider_bounds(
        calibration: CyclicJointCalibration,
    ) -> tuple[float, float, int, int]:
        lower_angle = calibration.raw_to_angle(calibration.lower_steps)
        upper_angle = calibration.raw_to_angle(calibration.upper_steps)
        if lower_angle <= upper_angle:
            return (
                lower_angle,
                upper_angle,
                calibration.lower_steps,
                calibration.upper_steps,
            )
        return (
            upper_angle,
            lower_angle,
            calibration.upper_steps,
            calibration.lower_steps,
        )

    def on_joint_state(self, message):
        for name in self.names:
            if name in message.name:
                index = message.name.index(name)
                if index < len(message.position):
                    self.actual[name] = float(message.position[index])
                    self.received.add(name)

    def on_active_mask(self, message):
        if len(message.data) != 6:
            self.status = (
                f"Ungültige active_mask erhalten: {list(message.data)}"
            )
            return
        self.active = [bool(value) for value in message.data]
        self.received_active_mask = True
        inactive = [
            f"{name}(ID {servo_id})"
            for name, servo_id, active in zip(
                self.names,
                self.servo_ids,
                self.active,
            )
            if not active
        ]
        if inactive:
            self.status = (
                "Deaktiviert, weil außerhalb/fehlerhaft: "
                + ", ".join(inactive)
            )

    def on_positions_steps(self, message):
        if len(message.data) != 6:
            self.status = (
                f"Ungültige positions_steps erhalten: {list(message.data)}"
            )
            return
        self.actual_steps = [int(value) for value in message.data]
        self.received_steps = True

    def ready(self) -> bool:
        return self.client.server_is_ready()

    def send(self, names: list[str], targets: list[float]):
        if not self.ready():
            self.status = "Controller nicht erreichbar"
            return
        if not names:
            self.status = "Kein aktiver Servo für dieses Ziel"
            return
        for name in names:
            if name not in self.names:
                self.status = f"Unbekannter Servo: {name}"
                return
            index = self.names.index(name)
            if not self.active[index]:
                self.status = f"{name} ist deaktiviert"
                return
        if len(names) != len(targets):
            self.status = "Interner Fehler: Namen/Ziele passen nicht zusammen"
            return
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = list(names)
        point = JointTrajectoryPoint()
        point.positions = [float(value) for value in targets]
        seconds = max(0.2, self.duration)
        point.time_from_start.sec = int(seconds)
        point.time_from_start.nanosec = int(
            (seconds - int(seconds)) * 1e9
        )
        goal.trajectory.points = [point]
        self.status = "Ziel wird gesendet: " + ", ".join(names)
        future = self.client.send_goal_async(goal)
        future.add_done_callback(self.goal_response)

    def goal_response(self, future):
        try:
            handle = future.result()
        except Exception as error:
            self.status = f"Senden fehlgeschlagen: {error}"
            return
        if not handle.accepted:
            self.status = "Ziel wurde abgelehnt"
            return
        self.status = "Motoren fahren ..."
        result = handle.get_result_async()
        result.add_done_callback(self.result_response)

    def result_response(self, future):
        try:
            result = future.result().result
            if result.error_code == FollowJointTrajectory.Result.SUCCESSFUL:
                self.status = "Ziel erreicht"
            else:
                self.status = f"Fehler: {result.error_string}"
        except Exception as error:
            self.status = f"Ausführung fehlgeschlagen: {error}"


class SixMotorSliderWindow(QWidget):
    RESOLUTION = 10000

    def __init__(self, node: SixMotorSliderNode):
        super().__init__()
        self.node = node
        self.setWindowTitle("SO-101: sechs kalibrierte Motoren")
        self.setMinimumWidth(850)
        self.sliders: list[QSlider] = []
        self.target_labels: list[QLabel] = []
        self.actual_labels: list[QLabel] = []
        self.synced_from_actual = [False] * 6

        info = QLabel(
            "Die individuellen Maximalpositionen stammen aus six_motor_calibration.yaml.\n"
            "Beim Start springen die Slider auf die aktuell gemessene Roboterposition.\n"
            "Alle Positionen werden als ST3215-Schritte angezeigt.\n"
            "Nur die Istposition zeigt zusätzlich die Abweichung von 0 rad in Grad.\n"
            "Servos außerhalb der Grenzen bleiben deaktiviert und werden nicht bewegt."
        )
        grid = QGridLayout()
        for column, text in enumerate(
            ("Gelenk", "Min Schritte", "Slider", "Soll Schritte", "Ist", "Max Schritte")
        ):
            grid.addWidget(QLabel(text), 0, column)

        for row, (name, bounds) in enumerate(
            zip(node.names, node.slider_bounds), start=1
        ):
            lower, upper, raw_left, raw_right = bounds
            slider = QSlider(Qt.Horizontal)
            slider.setRange(0, self.RESOLUTION)
            slider.setTracking(False)
            zero_fraction = (0.0 - lower) / (upper - lower)
            slider.setValue(
                round(max(0.0, min(1.0, zero_fraction)) * self.RESOLUTION)
            )
            target = QLabel("raw ----")
            actual = QLabel("kein Messwert")
            index = row - 1
            slider.valueChanged.connect(
                lambda _value, i=index: self.update_target(i)
            )
            slider.sliderReleased.connect(
                lambda i=index: self.send_one(i)
            )
            self.sliders.append(slider)
            self.target_labels.append(target)
            self.actual_labels.append(actual)
            self.update_target(index)
            grid.addWidget(QLabel(name), row, 0)
            grid.addWidget(QLabel(f"raw {raw_left}"), row, 1)
            grid.addWidget(slider, row, 2)
            grid.addWidget(target, row, 3)
            grid.addWidget(actual, row, 4)
            grid.addWidget(QLabel(f"raw {raw_right}"), row, 5)

        self.center_button = QPushButton("Alle in die kalibrierte Mitte (0 rad)")
        self.center_button.clicked.connect(self.send_center)
        self.status_label = QLabel(node.status)
        layout = QVBoxLayout()
        layout.addWidget(info)
        layout.addLayout(grid)
        layout.addWidget(self.center_button)
        layout.addWidget(self.status_label)
        self.setLayout(layout)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(20)

    def angle_for(self, index: int) -> float:
        lower, upper, _raw_left, _raw_right = self.node.slider_bounds[index]
        fraction = self.sliders[index].value() / self.RESOLUTION
        return lower + fraction * (upper - lower)

    def set_slider_to_angle(self, index: int, angle: float):
        lower, upper, _raw_left, _raw_right = self.node.slider_bounds[index]
        if upper <= lower:
            return
        fraction = (float(angle) - lower) / (upper - lower)
        fraction = max(0.0, min(1.0, fraction))
        slider = self.sliders[index]
        was_blocked = slider.blockSignals(True)
        slider.setValue(round(fraction * self.RESOLUTION))
        slider.blockSignals(was_blocked)
        self.update_target(index)

    def update_target(self, index: int):
        angle = self.angle_for(index)
        raw = self.node.calibrations[index].angle_to_raw(angle)
        self.target_labels[index].setText(
            f"raw {raw}"
        )

    def targets(self) -> list[float]:
        return [self.angle_for(index) for index in range(6)]

    def send_one(self, index: int):
        if not self.node.active[index]:
            self.node.status = f"{self.node.names[index]} ist deaktiviert"
            return
        self.node.send(
            [self.node.names[index]],
            [self.angle_for(index)],
        )

    def send_center(self):
        names: list[str] = []
        targets: list[float] = []
        for index, slider in enumerate(self.sliders):
            if not self.node.active[index]:
                continue
            lower, upper, _raw_left, _raw_right = self.node.slider_bounds[index]
            fraction = (0.0 - lower) / (upper - lower)
            slider.setValue(
                round(max(0.0, min(1.0, fraction)) * self.RESOLUTION)
            )
            names.append(self.node.names[index])
            targets.append(0.0)
        self.node.send(names, targets)

    def refresh(self):
        rclpy.spin_once(self.node, timeout_sec=0.0)
        ready = self.node.ready()
        for index, slider in enumerate(self.sliders):
            slider.setEnabled(ready and self.node.active[index])
            if not self.node.active[index]:
                self.actual_labels[index].setText("deaktiviert")
        self.center_button.setEnabled(ready and any(self.node.active))
        for index, name in enumerate(self.node.names):
            if self.node.active[index] and name in self.node.received:
                if (
                    not self.synced_from_actual[index]
                    and not self.sliders[index].isSliderDown()
                ):
                    self.set_slider_to_angle(index, self.node.actual[name])
                    self.synced_from_actual[index] = True
                degrees = math.degrees(self.node.actual[name])
                raw = self.node.actual_steps[index]
                if raw >= 0:
                    self.actual_labels[index].setText(
                        f"raw {raw}\nΔ Mitte {degrees:+.1f}°"
                    )
                else:
                    self.actual_labels[index].setText(
                        f"raw ----\nΔ Mitte {degrees:+.1f}°"
                    )
        if ready and self.node.status.startswith("Warte"):
            self.node.status = "Controller bereit"
        self.status_label.setText(self.node.status)


def main(args=None):
    rclpy.init(args=args)
    node = SixMotorSliderNode()
    app = QApplication(sys.argv)
    window = SixMotorSliderWindow(node)
    window.show()
    try:
        code = app.exec_()
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
    raise SystemExit(code)


if __name__ == "__main__":
    main()
