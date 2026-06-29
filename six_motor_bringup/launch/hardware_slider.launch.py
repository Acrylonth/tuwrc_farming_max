from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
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
            DeclareLaunchArgument("port", default_value="/dev/ttyACM0"),
            DeclareLaunchArgument("servo_id_1", default_value="1"),
            DeclareLaunchArgument("servo_id_2", default_value="2"),
            DeclareLaunchArgument("servo_id_3", default_value="3"),
            DeclareLaunchArgument("center_on_start", default_value="true"),
            DeclareLaunchArgument(
                "center_speed_steps_s", default_value="250"
            ),
            Node(
                package="six_motor_driver",
                executable="st3215_driver",
                parameters=[
                    {
                        "port": LaunchConfiguration("port"),
                        "servo_id_1": LaunchConfiguration("servo_id_1"),
                        "servo_id_2": LaunchConfiguration("servo_id_2"),
                        "servo_id_3": LaunchConfiguration("servo_id_3"),
                        "center_on_start": ParameterValue(
                            LaunchConfiguration("center_on_start"),
                            value_type=bool,
                        ),
                        "center_speed_steps_s": ParameterValue(
                            LaunchConfiguration("center_speed_steps_s"),
                            value_type=int,
                        ),
                    }
                ],
                output="screen",
            ),
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[{"robot_description": robot_description}],
                output="screen",
            ),
            Node(
                package="six_motor_bringup",
                executable="hardware_slider",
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
