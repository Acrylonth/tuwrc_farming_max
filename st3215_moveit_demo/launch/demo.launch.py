import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():
    package_share = get_package_share_directory("st3215_moveit_demo")
    moveit_config = (
        MoveItConfigsBuilder(
            "st3215_one_joint", package_name="st3215_moveit_demo"
        )
        .robot_description(file_path="urdf/st3215_one_joint.urdf.xacro")
        .robot_description_semantic(file_path="config/st3215_one_joint.srdf")
        .robot_description_kinematics(file_path="config/kinematics.yaml")
        .joint_limits(file_path="config/joint_limits.yaml")
        .trajectory_execution(file_path="config/moveit_controllers.yaml")
        .planning_pipelines(
            pipelines=["ompl"],
            default_planning_pipeline="ompl",
        )
        .to_moveit_configs()
    )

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
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                output="screen",
                parameters=[moveit_config.robot_description],
            ),
            Node(
                package="moveit_ros_move_group",
                executable="move_group",
                output="screen",
                parameters=[moveit_config.to_dict()],
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                output="log",
                arguments=[
                    "-d",
                    os.path.join(
                        package_share, "config", "st3215_moveit.rviz"
                    ),
                ],
                parameters=[
                    moveit_config.robot_description,
                    moveit_config.robot_description_semantic,
                    moveit_config.robot_description_kinematics,
                    moveit_config.planning_pipelines,
                    moveit_config.joint_limits,
                ],
            ),
        ]
    )
