# MoveIt im 6-Motor-System

Diese Datei beschreibt nur die MoveIt-Bedienung für den SO-101 mit sechs
ST3215-Servos.

## 1. Terminal vorbereiten

Vor dem ersten Start auf einem neuen PC zuerst das Haupttutorial bis zum Build
ausführen:

```text
SIX_MOTOR_TUTORIAL.md
```

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash
```

USB-Port finden:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
```

Port setzen:

```bash
export PORT=/dev/ttyACM1
```

Den Wert anpassen, falls dein PC einen anderen Port zeigt.

## 2. Hardware vor MoveIt testen

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py \
  port:=$PORT
```

Erwartung:

- Sliderfenster öffnet sich,
- Istwerte erscheinen,
- kleine Sliderbewegung bewegt den echten Roboter.

Wenn das nicht funktioniert, MoveIt noch nicht starten.

## 3. MoveIt starten

Alle anderen Programme schließen, die den Servo-Port benutzen.

```bash
ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT
```

Wichtig: MoveIt startet seinen eigenen `six_motor_driver`. Wenn der Slider mit
`/dev/ttyACM1` funktioniert, MoveIt aber ohne `port:=$PORT` gestartet wird,
versucht MoveIt standardmäßig `/dev/ttyACM0` zu öffnen. Dann bewegt sich die
Hardware nicht.

Das startet:

- `six_motor_driver`,
- `robot_state_publisher`,
- `move_group`,
- RViz.

## 4. In RViz bewegen

Im MotionPlanning-Panel:

```text
Planning Group: so101_arm
Goal State: small_test
Plan
Execute
```

Für die Rückkehr zur Nullstellung:

```text
Goal State: zero
Plan
Execute
```

Nicht mit großen Bewegungen anfangen.

## 5. Eigene Zielposition speichern

MoveIt schließen.

Treiber/Slider starten:

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py \
  port:=$PORT
```

Roboter in die gewünschte Stellung bringen.

In zweitem Terminal:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash

ros2 run six_motor_bringup save_current_pose meine_pose
```

Überschreiben:

```bash
ros2 run six_motor_bringup save_current_pose meine_pose --overwrite
```

## 6. Gespeicherte Ziele in MoveIt sichtbar machen

```bash
ros2 run six_motor_bringup sync_moveit_poses

colcon build --packages-select six_motor_moveit_config six_motor_bringup
source install/setup.bash
```

MoveIt neu starten:

```bash
ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT
```

Die gespeicherte Position erscheint jetzt bei:

```text
Goal State
```

## 7. Prüfen, ob MoveIt verbunden ist

In einem zweiten Terminal:

```bash
ros2 node list
```

Erwartet:

```text
/six_motor_driver
/move_group
/robot_state_publisher
/rviz2
```

Action-Server prüfen:

```bash
ros2 action list | grep six_motor
```

Erwartet:

```text
/six_motor_controller/follow_joint_trajectory
```

Echte Gelenkzustände prüfen:

```bash
ros2 topic echo /joint_states
```

Rohpositionen prüfen:

```bash
ros2 topic echo /six_motor/positions_steps
```

## 8. Wenn Slider geht, MoveIt aber nicht

In dieser Situation ist die Hardware grundsätzlich erreichbar. Dann liegt das
Problem fast immer zwischen MoveIt und dem Action-Server.

### 8.1 MoveIt wirklich mit richtigem Port starten

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
export PORT=/dev/ttyACM1

ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT
```

Den Port anpassen, falls dein PC etwas anderes zeigt.

### 8.2 Prüfen, ob der Treiber in MoveIt läuft

In zweitem Terminal:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
source install/setup.bash

ros2 node list | grep six_motor
ros2 action list | grep six_motor
ros2 topic list | grep six_motor
```

Erwartet:

```text
/six_motor_driver
/six_motor_controller/follow_joint_trajectory
/six_motor/active_mask
/six_motor/positions_steps
```

Wenn `/six_motor_driver` fehlt, ist der Treiber beim MoveIt-Start abgestürzt.
Dann steht die Ursache im MoveIt-Launch-Terminal, meistens ein falscher Port.

### 8.3 Testen, ob der MoveIt-Controller erreichbar ist

Ohne RViz, direkt über denselben Action-Server:

```bash
ros2 action send_goal \
  /six_motor_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory \
  "{trajectory: {joint_names: ['1','2','3','4','5','6'], points: [{positions: [0.05,0,0,0,0,0], time_from_start: {sec: 2}}]}}"
```

Wenn sich Gelenk `1` hier bewegt, ist der Treiber korrekt. Dann liegt das
Problem in der RViz-/MoveIt-Bedienung oder in der geplanten Zielpose.

Wenn auch dieser direkte Action-Test nichts bewegt, läuft zwar ROS, aber der
Treiber nimmt das Ziel nicht an. Dann die Fehlermeldung im Terminal mit
`six_motor_driver` prüfen.

### 8.4 In RViz richtig ausführen

Im MotionPlanning-Panel:

```text
Planning Group: so101_arm
Goal State: small_test
Plan
Execute
```

Nur `Plan` bewegt die echte Hardware nicht. Die Motoren bewegen sich erst bei
`Execute`.

## 9. Langsame Nullübergänge

Wenn ein Gelenk über den ST3215-Sensorübergang `4095 ↔ 0` fährt, nutzt der
Treiber den Rotationsmodus.

Langsamer starten:

```bash
ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT wrap_rotate_speed_steps_s:=60
```

## 10. Häufige Meldungen

### `No kinematics plugins defined`

Aktuell normal.

Das System plant Gelenkwinkel. Es plant noch keine Greifer-Pose im Raum.

### RViz bewegt sich, echter Roboter nicht

Prüfen:

```bash
ros2 action list | grep six_motor
ros2 node list
```

Wenn `/six_motor_driver` fehlt, läuft der Hardwaretreiber nicht.

### Keine Motorposition in RViz

Prüfen:

```bash
ros2 topic echo /joint_states
```

Wenn nichts kommt, läuft der Treiber nicht oder der Port ist falsch.

## 11. Dateien

MoveIt-Start:

```text
six_motor_moveit_config/launch/moveit.launch.py
```

MoveIt-Zielpositionen:

```text
six_motor_moveit_config/config/so101.srdf
```

Gespeicherte eigene Positionen:

```text
six_motor_bringup/config/saved_poses.yaml
```

Hardwaretreiber:

```text
six_motor_driver/six_motor_driver/six_motor_driver.py
```
