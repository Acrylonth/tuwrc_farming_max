from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource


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
            "joint_states_output": "/joint_states",
        }.items(),
    )

    moveit = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(moveit_share / "launch" / "moveit.launch.py")
        ),
        launch_arguments={
            "controller_mode": "sim",
            "use_sim_time": "true",
        }.items(),
    )

    return LaunchDescription([simulation, moveit])
