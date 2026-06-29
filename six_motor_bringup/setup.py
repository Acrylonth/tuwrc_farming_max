from glob import glob
import os

from setuptools import find_packages, setup


package_name = "six_motor_bringup"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
        (os.path.join("share", package_name, "config"), glob("config/*.yaml")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="max",
    maintainer_email="max@example.com",
    description="Bringup for the six-motor SO-101 robot",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "trajectory_mirror = six_motor_bringup.trajectory_mirror:main",
            "hardware_slider = six_motor_bringup.hardware_slider:main",
            "six_motor_slider = six_motor_bringup.six_motor_slider:main",
            "save_current_pose = six_motor_bringup.save_current_pose:main",
            "sync_moveit_poses = six_motor_bringup.sync_moveit_poses:main",
        ],
    },
)
