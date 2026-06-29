from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    gazebo_share = Path(get_package_share_directory("six_motor_gazebo"))
    moveit_share = Path(
        get_package_share_directory("six_motor_moveit_config")
    )

    simulation = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(gazebo_share / "launch" / "simulation.launch.py")
        ),
        launch_arguments={
            "start_rsp": "false",
            "joint_states_output": "/sim/joint_states",
        }.items(),
    )

    driver = Node(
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
                "joint_states_topic": "/joint_states",
            }
        ],
        output="screen",
    )

    mirror = Node(
        package="six_motor_bringup",
        executable="trajectory_mirror",
        output="screen",
    )

    moveit = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(moveit_share / "launch" / "moveit.launch.py")
        ),
        launch_arguments={
            "controller_mode": "mirror",
            "use_sim_time": "false",
        }.items(),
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
            simulation,
            driver,
            mirror,
            moveit,
        ]
    )
