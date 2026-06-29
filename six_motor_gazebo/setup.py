from glob import glob
import os

from setuptools import find_packages, setup


package_name = "six_motor_gazebo"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (os.path.join("share", package_name, "config"), glob("config/*.yaml")),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
        (os.path.join("share", package_name, "worlds"), glob("worlds/*.world")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="max",
    maintainer_email="max@example.com",
    description="Gazebo simulation package for the six-motor robot",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "joint_state_relay = six_motor_gazebo.joint_state_relay:main",
        ],
    },
)
