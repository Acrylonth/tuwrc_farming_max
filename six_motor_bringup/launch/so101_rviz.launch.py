from pathlib import Path

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    lerobot_share = Path(get_package_share_directory("lerobot_description"))
    driver_share = Path(get_package_share_directory("six_motor_driver"))

    model = lerobot_share / "urdf" / "so101_base.xacro"
    rviz_config = lerobot_share / "rviz" / "display.rviz"
    calibration = driver_share / "config" / "six_motor_calibration.yaml"

    use_hardware = LaunchConfiguration("use_hardware")

    robot_description = ParameterValue(
        Command(["xacro ", str(model)]),
        value_type=str,
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "use_hardware",
                default_value="false",
                description=(
                    "false: SO-101 nur in RViz mit GUI-Reglern anzeigen; "
                    "true: echte ST3215-JointStates für RViz verwenden"
                ),
            ),
            DeclareLaunchArgument(
                "use_slider",
                default_value="false",
                description=(
                    "true: zusätzlich das 6-Motor-Sliderpanel starten. "
                    "Nur zusammen mit use_hardware:=true sinnvoll."
                ),
            ),
            DeclareLaunchArgument("port", default_value="/dev/ttyACM0"),
            DeclareLaunchArgument(
                "calibration_file",
                default_value=str(calibration),
            ),
            DeclareLaunchArgument("center_on_start", default_value="false"),
            DeclareLaunchArgument("bridge_sensor_wrap", default_value="true"),
            DeclareLaunchArgument("wrap_chunk_steps", default_value="10"),
            DeclareLaunchArgument(
                "wrap_rotate_speed_steps_s", default_value="120"
            ),
            Node(
                package="robot_state_publisher",
                executable="robot_state_publisher",
                parameters=[{"robot_description": robot_description}],
                output="screen",
            ),
            Node(
                package="joint_state_publisher_gui",
                executable="joint_state_publisher_gui",
                condition=UnlessCondition(use_hardware),
                output="screen",
            ),
            Node(
                package="six_motor_driver",
                executable="six_motor_driver",
                condition=IfCondition(use_hardware),
                parameters=[
                    LaunchConfiguration("calibration_file"),
                    {
                        "port": LaunchConfiguration("port"),
                        "center_on_start": ParameterValue(
                            LaunchConfiguration("center_on_start"),
                            value_type=bool,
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
                condition=IfCondition(LaunchConfiguration("use_slider")),
                parameters=[LaunchConfiguration("calibration_file")],
                output="screen",
            ),
            Node(
                package="rviz2",
                executable="rviz2",
                name="rviz2",
                arguments=["-d", str(rviz_config)],
                output="screen",
            ),
        ]
    )
