from pathlib import Path
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
)
from launch.conditions import IfCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.substitutions import LaunchConfiguration
import xacro


def generate_launch_description():
    description_share = Path(
        get_package_share_directory("six_motor_description")
    )
    gazebo_share = Path(get_package_share_directory("six_motor_gazebo"))
    gazebo_ros_share = Path(get_package_share_directory("gazebo_ros"))

    xacro_file = description_share / "urdf" / "six_motor.urdf.xacro"
    world_file = gazebo_share / "worlds" / "empty.world"

    # Gazebo braucht zwingend die Variante mit gazebo_ros2_control.
    # Im Sim-/Mirror-Bringup veröffentlicht MoveIt parallel ein URDF ohne
    # Gazebo-Plugin auf /robot_description. Deshalb darf spawn_entity nicht
    # dieses Topic verwenden, sondern erhält eine eigene erzeugte URDF-Datei.
    gazebo_robot_description = xacro.process_file(
        str(xacro_file),
        mappings={"use_gazebo": "true"},
    ).toxml()
    temporary_urdf = tempfile.NamedTemporaryFile(
        mode="w",
        prefix="six_motor_gazebo_",
        suffix=".urdf",
        delete=False,
    )
    temporary_urdf.write(gazebo_robot_description)
    temporary_urdf.close()

    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            str(gazebo_ros_share / "launch" / "gazebo.launch.py")
        ),
        launch_arguments={"world": str(world_file)}.items(),
    )

    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        condition=IfCondition(LaunchConfiguration("start_rsp")),
        parameters=[
            {"robot_description": gazebo_robot_description},
            {"use_sim_time": True},
        ],
        output="screen",
    )

    spawn_robot = Node(
        package="gazebo_ros",
        executable="spawn_entity.py",
        arguments=[
            "-file",
            temporary_urdf.name,
            "-entity",
            "three_motor_robot",
        ],
        output="screen",
    )

    joint_state_broadcaster = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager",
        ],
        output="screen",
    )

    trajectory_controller = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "sim_motor_controller",
            "--controller-manager",
            "/controller_manager",
        ],
        output="screen",
    )

    joint_state_relay = Node(
        package="six_motor_gazebo",
        executable="joint_state_relay",
        parameters=[
            {
                "use_sim_time": True,
                "output_topic": LaunchConfiguration("joint_states_output"),
            }
        ],
        output="screen",
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument("start_rsp", default_value="true"),
            DeclareLaunchArgument(
                "joint_states_output", default_value="/joint_states"
            ),
            gazebo,
            robot_state_publisher,
            spawn_robot,
            RegisterEventHandler(
                OnProcessExit(
                    target_action=spawn_robot,
                    on_exit=[joint_state_broadcaster],
                )
            ),
            RegisterEventHandler(
                OnProcessExit(
                    target_action=joint_state_broadcaster,
                    on_exit=[trajectory_controller, joint_state_relay],
                )
            ),
        ]
    )
