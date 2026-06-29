#!/usr/bin/env python3
"""Write saved poses into MoveIt's SO-101 SRDF as group_state entries."""

from __future__ import annotations

import argparse
from pathlib import Path
import xml.etree.ElementTree as ET

import yaml


JOINT_NAMES = ["1", "2", "3", "4", "5", "6"]
GROUP_NAME = "so101_arm"
PROTECTED_POSES = {"zero", "small_test", "wrist_test"}


def source_root() -> Path:
    return Path.home() / "ros2_ws" / "src" / "six_motor_system"


def default_pose_file() -> Path:
    return source_root() / "six_motor_bringup" / "config" / "saved_poses.yaml"


def default_srdf_file() -> Path:
    return source_root() / "six_motor_moveit_config" / "config" / "so101.srdf"


def indent(element: ET.Element, level: int = 0):
    space = "\n" + level * "  "
    if len(element):
        if not element.text or not element.text.strip():
            element.text = space + "  "
        for child in element:
            indent(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = space
    if level and (not element.tail or not element.tail.strip()):
        element.tail = space


def read_saved_poses(path: Path) -> dict:
    data = yaml.safe_load(path.read_text()) if path.exists() else {}
    return (data or {}).get("poses") or {}


def remove_generated_states(root: ET.Element):
    for state in list(root.findall("group_state")):
        name = state.attrib.get("name", "")
        group = state.attrib.get("group", "")
        if group == GROUP_NAME and name not in PROTECTED_POSES:
            root.remove(state)


def add_pose(root: ET.Element, name: str, joints: dict):
    state = ET.SubElement(root, "group_state", name=name, group=GROUP_NAME)
    for joint_name in JOINT_NAMES:
        value = float(joints[joint_name])
        ET.SubElement(
            state,
            "joint",
            name=joint_name,
            value=f"{value:.8f}",
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Schreibt gespeicherte Posen aus saved_poses.yaml in die "
            "MoveIt-SRDF."
        )
    )
    parser.add_argument("--poses", type=Path, default=default_pose_file())
    parser.add_argument("--srdf", type=Path, default=default_srdf_file())
    args = parser.parse_args(argv)

    if not args.srdf.is_file():
        raise FileNotFoundError(f"SRDF nicht gefunden: {args.srdf}")

    saved_poses = read_saved_poses(args.poses)
    tree = ET.parse(args.srdf)
    root = tree.getroot()

    remove_generated_states(root)
    for pose_name, pose in saved_poses.items():
        joints = pose.get("joints", {})
        missing = [name for name in JOINT_NAMES if name not in joints]
        if missing:
            raise RuntimeError(
                f"Pose '{pose_name}' ist unvollständig; fehlt: {missing}"
            )
        add_pose(root, pose_name, joints)

    indent(root)
    tree.write(args.srdf, encoding="utf-8", xml_declaration=True)

    print(f"{len(saved_poses)} gespeicherte Pose(n) in {args.srdf} geschrieben")
    if saved_poses:
        print("Posen:")
        for name in saved_poses:
            print(f"  - {name}")
    print("\nDanach bauen und MoveIt neu starten:")
    print("  colcon build --packages-select six_motor_moveit_config")
    print("  source install/setup.bash")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
