from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    driver_share = Path(get_package_share_directory("six_motor_driver"))
    calibration = driver_share / "config" / "six_motor_calibration.yaml"

    return LaunchDescription(
        [
            DeclareLaunchArgument("port", default_value="/dev/ttyACM0"),
            DeclareLaunchArgument(
                "calibration_file", default_value=str(calibration)
            ),
            DeclareLaunchArgument("center_on_start", default_value="false"),
            DeclareLaunchArgument(
                "center_speed_steps_s", default_value="180"
            ),
            DeclareLaunchArgument("bridge_sensor_wrap", default_value="true"),
            DeclareLaunchArgument("wrap_chunk_steps", default_value="10"),
            DeclareLaunchArgument(
                "wrap_rotate_speed_steps_s", default_value="120"
            ),
            Node(
                package="six_motor_driver",
                executable="six_motor_driver",
                parameters=[
                    LaunchConfiguration("calibration_file"),
                    {
                        "port": LaunchConfiguration("port"),
                        "center_on_start": ParameterValue(
                            LaunchConfiguration("center_on_start"),
                            value_type=bool,
                        ),
                        "center_speed_steps_s": ParameterValue(
                            LaunchConfiguration("center_speed_steps_s"),
                            value_type=int,
                        ),
                        "bridge_sensor_wrap": ParameterValue(
                            LaunchConfiguration("bridge_sensor_wrap"),
                            value_type=bool,
                        ),
                        "wrap_chunk_steps": ParameterValue(
                            LaunchConfiguration("wrap_chunk_steps"),
                            value_type=int,
                        ),
                        "wrap_rotate_speed_steps_s": ParameterValue(
                            LaunchConfiguration("wrap_rotate_speed_steps_s"),
                            value_type=int,
                        ),
                    },
                ],
                output="screen",
            ),
            Node(
                package="six_motor_bringup",
                executable="six_motor_slider",
                parameters=[LaunchConfiguration("calibration_file")],
                output="screen",
            ),
        ]
    )
