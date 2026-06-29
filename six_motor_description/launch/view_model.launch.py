from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch.substitutions import Command


def generate_launch_description():
    description_share = Path(
        get_package_share_directory("six_motor_description")
    )
    xacro_file = description_share / "urdf" / "six_motor.urdf.xacro"
    rviz_config = description_share / "rviz" / "view_model.rviz"

    robot_description = ParameterValue(
        Command(["xacro ", str(xacro_file), " use_gazebo:=false"]),
        value_type=str,
    )

    return LaunchDescription(
        [
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[{"robot_description": robot_description}],
                output="screen",
            ),
            Node(
                package="joint_state_publisher_gui",
                executable="joint_state_publisher_gui",
                parameters=[
                    {
                        "robot_description": robot_description,
                        "rate": 30,
                    }
                ],
                output="screen",
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                arguments=["-d", str(rviz_config)],
                output="screen",
            ),
        ]
    )
