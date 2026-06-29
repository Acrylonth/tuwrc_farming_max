from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription(
        [
            DeclareLaunchArgument("port", default_value=""),
            DeclareLaunchArgument("servo_id", default_value="1"),
            Node(
                package="st3215_moveit_demo",
                executable="st3215_trajectory_controller",
                output="screen",
                parameters=[
                    {
                        "port": LaunchConfiguration("port"),
                        "servo_id": LaunchConfiguration("servo_id"),
                    }
                ],
            ),
        ]
    )
