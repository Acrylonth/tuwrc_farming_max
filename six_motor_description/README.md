# 1. Gemeinsames Robotermodell

Dieses Paket enthält ausschließlich die Beschreibung des dreiachsigen
Roboters. Es spricht weder mit den echten Motoren noch direkt mit MoveIt.

## Dateien

- `package.xml`: Name, Version und ROS-Abhängigkeiten des Pakets.
- `CMakeLists.txt`: Installiert die Ordner `urdf` und `launch`.
- `urdf/materials.xacro`: Wiederverwendbare Farben.
- `urdf/six_motor.urdf.xacro`: Geometrie, drei Gelenke, Massen und Grenzwerte.
- `urdf/six_motor.ros2_control.xacro`: drei ros2_control-Schnittstellen.
- `launch/view_model.launch.py`: Reiner RViz-Test mit manuellem Schieberegler.
- `rviz/view_model.rviz`: Setzt `world` als festes Bezugssystem und zeigt
  RobotModel sowie den TF-Baum.

## Warum Xacro?

Xacro ist URDF mit Variablen, Includes und Bedingungen. Dadurch verwenden
RViz, MoveIt, Gazebo und der reale Roboter dasselbe Grundmodell. Der Parameter
`use_gazebo` schaltet nur den Gazebo-spezifischen Teil hinzu.

## Test

```bash
cd /home/max/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select six_motor_description
source install/setup.bash
ros2 launch six_motor_description view_model.launch.py
```

Im Fenster `Joint State Publisher` verändern drei Regler die Gelenke
`motor_joint_1` bis `motor_joint_3`. Es wird kein echter Motor bewegt.

Der Signalweg ist:

```text
Joint State Publisher GUI
        ↓ /joint_states
robot_state_publisher
        ↓ /tf
RViz RobotModel
```

Jeder Regler reicht von `-1.0` bis `+1.0` rad. Die drei orangefarbenen Glieder
bilden vorerst eine ebene serielle Kette mit Z-Drehachsen.
