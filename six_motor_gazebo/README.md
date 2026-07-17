# 3. Gazebo-Simulation

Dieses Paket ersetzt die drei echten Motoren durch simulierte Physik. Die
Gelenke heißen `motor_joint_1`, `motor_joint_2` und `motor_joint_3`.

## Dateien

- `config/controllers.yaml`: konfiguriert zwei Standardcontroller:
  - `joint_state_broadcaster` liest die simulierten Gelenkpositionen.
  - `sim_motor_controller` nimmt `FollowJointTrajectory`-Ziele an.
- `worlds/empty.sdf`: Boden, Licht und Physik-Zeitschritt.
- `launch/simulation.launch.py`: startet Gazebo, lädt das URDF, spawnt den
  Roboter und aktiviert beide Controller.
- `joint_state_relay.py`: kopiert den simulierten Zustand auf `/joint_states`,
  damit MoveIt und `robot_state_publisher` dieselbe Standardschnittstelle
  sehen wie beim echten Roboter.

## Standardschnittstelle der Simulation

```text
/sim_motor_controller/follow_joint_trajectory
```

Sie verwendet exakt denselben Action-Typ und dieselbe Gelenkreihenfolge wie
der echte Treiber.

## Noch benötigte Systempakete

```bash
sudo apt install \
  ros-jazzy-ros2-control \
  ros-jazzy-ros2-controllers \
  ros-jazzy-ros-gz \
  ros-jazzy-gz-ros2-control
```

Unter Jazzy wird das neue Gazebo ("gz sim", Version Harmonic) verwendet,
nicht mehr Gazebo Classic. `ros-jazzy-ros-gz` installiert den Simulator
samt ROS-Bridge automatisch mit.

## Test

```bash
ros2 launch six_motor_gazebo simulation.launch.py
```
