from glob import glob
import os

from setuptools import find_packages, setup


package_name = "st3215_moveit_demo"

setup(
    name=package_name,
    version="0.1.0",
    packages=find_packages(),
    data_files=[
        ("share/ament_index/resource_index/packages", [f"resource/{package_name}"]),
        (f"share/{package_name}", ["package.xml"]),
        (os.path.join("share", package_name, "launch"), glob("launch/*.launch.py")),
        (os.path.join("share", package_name, "config"), glob("config/*")),
        (os.path.join("share", package_name, "urdf"), glob("urdf/*")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="max",
    maintainer_email="max@example.com",
    description="MoveIt 2 demo and hardware bridge for one ST3215 servo",
    license="Apache-2.0",
    entry_points={
        "console_scripts": [
            "st3215_trajectory_controller = "
            "st3215_moveit_demo.trajectory_controller:main",
        ],
    },
)
