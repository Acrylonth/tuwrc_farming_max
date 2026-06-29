#!/usr/bin/env python3
"""Save the current SO-101 joint state as a named pose."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import rclpy
import yaml
from sensor_msgs.msg import JointState


JOINT_NAMES = ["1", "2", "3", "4", "5", "6"]


def default_pose_file() -> Path:
    source_path = (
        Path.home()
        / "ros2_ws"
        / "src"
        / "six_motor_system"
        / "six_motor_bringup"
        / "config"
        / "saved_poses.yaml"
    )
    if source_path.is_file():
        return source_path

    from ament_index_python.packages import get_package_share_directory

    return (
        Path(get_package_share_directory("six_motor_bringup"))
        / "config"
        / "saved_poses.yaml"
    )


def sanitize_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_]+", "_", name.strip())
    cleaned = cleaned.strip("_")
    if not cleaned:
        raise ValueError("Der Positionsname darf nicht leer sein")
    if cleaned[0].isdigit():
        cleaned = "pose_" + cleaned
    return cleaned


def read_pose_file(path: Path) -> dict:
    if not path.exists():
        return {"poses": {}}
    data = yaml.safe_load(path.read_text()) or {}
    if "poses" not in data or data["poses"] is None:
        data["poses"] = {}
    return data


def wait_for_joint_state(topic: str, timeout: float) -> JointState:
    rclpy.init()
    node = rclpy.create_node("save_current_pose")
    latest: JointState | None = None

    def callback(message: JointState):
        nonlocal latest
        if all(name in message.name for name in JOINT_NAMES):
            latest = message

    node.create_subscription(JointState, topic, callback, 10)
    deadline = node.get_clock().now().nanoseconds / 1e9 + timeout
    try:
        while rclpy.ok():
            rclpy.spin_once(node, timeout_sec=0.1)
            if latest is not None:
                return latest
            now = node.get_clock().now().nanoseconds / 1e9
            if now >= deadline:
                raise TimeoutError(
                    f"Keine vollständigen JointStates auf {topic} erhalten"
                )
    finally:
        node.destroy_node()
        rclpy.shutdown()

    raise TimeoutError(f"Keine JointStates auf {topic} erhalten")


def positions_from_message(message: JointState) -> list[float]:
    values: list[float] = []
    for name in JOINT_NAMES:
        index = message.name.index(name)
        values.append(round(float(message.position[index]), 8))
    return values


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Speichert die aktuelle SO-101-Position als benannte Pose."
    )
    parser.add_argument("name", help="Name der Pose, z. B. pickup_start")
    parser.add_argument("--topic", default="/joint_states")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--file", type=Path, default=default_pose_file())
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Bestehende Pose mit gleichem Namen überschreiben",
    )
    args = parser.parse_args(argv)

    pose_name = sanitize_name(args.name)
    message = wait_for_joint_state(args.topic, args.timeout)
    positions = positions_from_message(message)

    data = read_pose_file(args.file)
    if pose_name in data["poses"] and not args.overwrite:
        print(
            f"Pose '{pose_name}' existiert bereits. Nutze --overwrite.",
            file=sys.stderr,
        )
        return 2

    data["poses"][pose_name] = {
        "group": "so101_arm",
        "joints": dict(zip(JOINT_NAMES, positions)),
    }
    args.file.parent.mkdir(parents=True, exist_ok=True)
    args.file.write_text(
        yaml.safe_dump(data, sort_keys=False, allow_unicode=True)
    )

    print(f"Pose '{pose_name}' gespeichert in {args.file}")
    print("Positionen:")
    for name, value in zip(JOINT_NAMES, positions):
        print(f"  {name}: {value:.8f}")
    print("\nDanach für MoveIt synchronisieren:")
    print("  ros2 run six_motor_bringup sync_moveit_poses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
