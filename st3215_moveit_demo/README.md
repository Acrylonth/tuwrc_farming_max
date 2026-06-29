# ST3215 MoveIt 2 Demo

Diese ROS-2-Humble-Anwendung steuert einen einzelnen ST3215/Feetech-Servo
über MoveIt 2.

Der beim Start gelesene Servo-Schritt wird als `0 rad` verwendet. MoveIt darf
den Motor relativ dazu im Bereich `-1.0 ... +1.0 rad` bewegen. Beim Beenden
des Hardware-Nodes wird das Drehmoment ausgeschaltet.

Die Startposition muss mindestens etwa 652 Schritte von `0` und `4095`
entfernt sein, damit der volle Bereich von ±1 rad in beide Richtungen
verfügbar ist. Liegt der Servo nahe einer Grenze, zunächst kontrolliert in
Richtung Mitte bewegen:

```bash
python3 /home/max/motor_control.py --port /dev/ttyACM0 --id 1
# Bei Position nahe 0:
python3 /home/max/motor_control.py --port /dev/ttyACM0 --id 1 --jog 800
# Bei Position nahe 4095:
python3 /home/max/motor_control.py --port /dev/ttyACM0 --id 1 --jog -800
```

## Abhängigkeiten

```bash
sudo apt update
sudo apt install ros-humble-moveit ros-humble-control-msgs ros-humble-xacro python3-serial
```

## Bauen

```bash
cd /home/max/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select st3215_moveit_demo
source install/setup.bash
```

## Starten

```bash
ros2 launch st3215_moveit_demo demo.launch.py port:=/dev/ttyACM0 servo_id:=1
```

In RViz:

1. Planning Group `motor` auswählen.
2. Unter Goal State `left`, `right` oder `zero` wählen.
3. `Plan & Execute` drücken.

Alternativ lässt sich nur der Hardware-Controller starten:

```bash
ros2 launch st3215_moveit_demo hardware.launch.py port:=/dev/ttyACM0
```

und direkt testen:

```bash
ros2 action send_goal \
  /st3215_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: [motor_joint], points: [{positions: [0.3], time_from_start: {sec: 2}}]}}"
```
