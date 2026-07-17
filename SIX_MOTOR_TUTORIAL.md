# 6-Motor-System: Start, Test und Bedienung

Stand: 29. Juni 2026

Dieses System steuert einen SO-101-Roboter mit sechs ST3215-Servos über einen
gemeinsamen seriellen Bus.

Verwendet wird nur die eigene Python-/ROS-2-Steuerung:

```text
ST3215-Servos
  <-> six_motor_driver
  <-> /joint_states
  <-> RViz / MoveIt / Slider
```

## 1. Was funktioniert

Aktuell unterstützt das 6-Motor-System:

- sechs ST3215-Servos mit IDs `1` bis `6`,
- fortlaufendes Auslesen der Rohpositionen,
- Kalibrierung von Endpositionen und Nullstellung,
- echtes Hardware-Sliderpanel,
- Anzeige des SO-101 in RViz,
- MoveIt-Planung im Gelenkraum,
- Speichern aktueller Roboterpositionen als MoveIt-Zielpositionen.

Die Gelenke heißen in ROS/MoveIt:

```text
1, 2, 3, 4, 5, 6
```

## 2. Sicherheit

- Roboter vor jedem Start freistellen.
- Nicht zwei Programme gleichzeitig auf denselben USB-Port zugreifen lassen.
- Erste Bewegungen immer klein ausführen.
- Bei Blockade, Geräusch oder Erwärmung sofort mit `Ctrl+C` stoppen.
- Wenn der Roboter zusammengebaut ist, Arm beim Testen abstützen.

## 3. Auf einem neuen PC vorbereiten

### 3.1 Benötigte Software

Voraussetzung ist ROS 2 Jazzy (Ubuntu 24.04).

Falls Pakete fehlen, diese installieren:

```bash
sudo apt update
sudo apt install \
  python3-colcon-common-extensions \
  python3-pyqt5 \
  python3-serial \
  ros-jazzy-moveit \
  ros-jazzy-xacro \
  ros-jazzy-robot-state-publisher \
  ros-jazzy-joint-state-publisher-gui \
  ros-jazzy-rviz2
```

Der Treiber braucht außerdem die Python-Bibliothek `st3215` (Ansteuerung der
Feetech-Servos). Sie kommt über pip, nicht über apt:

```bash
pip3 install --user --break-system-packages st3215
```

(`--break-system-packages` ist ab Ubuntu 24.04 nötig, damit pip außerhalb
von apt installieren darf. Alternativ kann die Bibliothek als Ordner unter
`~/libs/python-st3215` liegen – der Treiber sucht dort automatisch.)

Nur wenn zusätzlich die Gazebo-Simulation genutzt werden soll:

```bash
sudo apt install \
  ros-jazzy-ros2-control \
  ros-jazzy-ros2-controllers \
  ros-jazzy-ros-gz \
  ros-jazzy-gz-ros2-control
```

### 3.2 Workspace kopieren

Der komplette Ordner muss in einen ROS-2-Workspace kopiert werden:

```text
~/ros2_ws/src/six_motor_system
```

Danach sollte die Struktur so aussehen:

```text
~/ros2_ws/src/six_motor_system/
├── six_motor_driver/
├── six_motor_bringup/
├── six_motor_moveit_config/
├── lerobot_description/
├── SIX_MOTOR_TUTORIAL.md
└── MOVEIT_TUTORIAL.md
```

### 3.3 ROS laden und Pakete bauen

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash

colcon build --packages-select \
  lerobot_description \
  six_motor_driver \
  six_motor_bringup \
  six_motor_moveit_config

source install/setup.bash
```

In jedem neuen Terminal:

```bash
cd ~/ros2_ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

## 4. USB-Port finden

Treiber anschließen und prüfen:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
```

Beispiele:

```text
/dev/ttyACM0
/dev/ttyACM1
/dev/ttyUSB0
```

Den gefundenen Port als Variable setzen:

```bash
export PORT=/dev/ttyACM1
```

Wenn kein Port erscheint, ist der USB-Adapter nicht in Ubuntu sichtbar. Bei
WSL muss das USB-Gerät zuerst unter Windows an WSL weitergereicht werden.

Auf einem frisch installierten Ubuntu fehlt dem Benutzer meist noch das Recht,
serielle Ports zu öffnen ("Permission denied" beim Start des Treibers):

```bash
sudo usermod -aG dialout $USER
```

Danach einmal ab- und wieder anmelden (oder neu starten).

## 5. Servo-IDs prüfen

Alle sechs Servos müssen eindeutig die IDs `1` bis `6` haben.

Passiv auslesen:

```bash
ros2 launch six_motor_driver read_six_positions.launch.py \
  port:=$PORT
```

Erwartung:

```text
ID 1: ...
ID 2: ...
ID 3: ...
ID 4: ...
ID 5: ...
ID 6: ...
```

Wenn eine ID fehlt:

- Stromversorgung prüfen,
- Buskabel prüfen,
- Servo-ID prüfen,
- sicherstellen, dass kein anderes Programm den Port benutzt.

## 6. Servo-ID ändern

Während einer ID-Änderung darf nur der eine Servo angeschlossen sein, dessen ID
geändert wird.

Beispiel: Servo von ID `1` auf ID `3` ändern:

```bash
ros2 run six_motor_driver configure_servo_id \
  --port $PORT --old-id 1 --new-id 3
```

Danach wieder alle sechs Servos anschließen und Abschnitt 5 ausführen.

## 7. Kalibrierung

Die Kalibrierung liegt hier:

```text
six_motor_driver/config/six_motor_calibration.yaml
```

Sie enthält:

- Servo-IDs,
- Gelenknamen,
- untere Rohwertgrenzen,
- obere Rohwertgrenzen,
- Nullpositionen,
- Drehrichtungen.

Kalibrierung starten:

```bash
ros2 run six_motor_driver calibrate_six_endpoints \
  --port $PORT
```

Nur ein Gelenk neu kalibrieren:

```bash
ros2 run six_motor_driver calibrate_six_endpoints \
  --port $PORT --only 3
```

Nur die Nullstellung eines Gelenks ändern:

```bash
ros2 run six_motor_driver calibrate_six_endpoints \
  --port $PORT --only 6 --zero-only
```

Nach Änderungen neu bauen:

```bash
cd ~/ros2_ws
colcon build --packages-select six_motor_driver six_motor_moveit_config
source install/setup.bash
```

## 8. Hardware mit Slidern testen

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py \
  port:=$PORT
```

Das startet:

- `six_motor_driver`,
- das Sliderpanel,
- `/joint_states`,
- `/six_motor/positions_steps`,
- `/six_motor_controller/follow_joint_trajectory`.

Im Sliderpanel:

1. Warten, bis Istwerte angezeigt werden.
2. Einen Slider nur wenig bewegen.
3. Slider loslassen.
4. Prüfen, ob genau das gewünschte Gelenk fährt.

Prüfen in einem zweiten Terminal:

```bash
ros2 topic echo /six_motor/positions_steps
```

und:

```bash
ros2 topic echo /joint_states
```

## 9. SO-101 in RViz anzeigen

Nur anzeigen, ohne Hardware:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py
```

Mit echter Hardware:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py \
  use_hardware:=true port:=$PORT
```

Mit Hardware und Slider:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py \
  use_hardware:=true use_slider:=true port:=$PORT
```

## 10. MoveIt starten

```bash
ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT
```

In RViz:

```text
Planning Group: so101_arm
Goal State: small_test
Plan
Execute
```

Die Warnung `No kinematics plugins defined` ist aktuell normal. Es wird im
Gelenkraum geplant, nicht mit einer Greifer-Pose im Raum.

## 11. Eigene Positionen speichern

Treiber starten:

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py \
  port:=$PORT
```

Roboter in gewünschte Stellung bringen.

In zweitem Terminal speichern:

```bash
ros2 run six_motor_bringup save_current_pose pickup_start
```

Weitere Position:

```bash
ros2 run six_motor_bringup save_current_pose pickup_down
```

Überschreiben:

```bash
ros2 run six_motor_bringup save_current_pose pickup_start --overwrite
```

Gespeicherte Positionen liegen hier:

```text
six_motor_bringup/config/saved_poses.yaml
```

## 12. Gespeicherte Positionen in MoveIt übernehmen

```bash
ros2 run six_motor_bringup sync_moveit_poses

colcon build --packages-select six_motor_moveit_config six_motor_bringup
source install/setup.bash
```

Danach MoveIt neu starten:

```bash
ros2 launch six_motor_moveit_config moveit.launch.py \
  port:=$PORT
```

Die gespeicherten Posen erscheinen im MotionPlanning-Panel als `Goal State`.

## 13. Häufige Fehler

### Port existiert nicht

Fehler:

```text
could not open port /dev/ttyACM0
```

Lösung:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
export PORT=/dev/ttyACM1
```

Danach Befehle mit `port:=$PORT` starten.

### Slider wartet auf Controller

Prüfen:

```bash
ros2 node list
ros2 action list | grep six_motor
```

Erwartet:

```text
/six_motor_driver
/six_motor_controller/follow_joint_trajectory
```

Wenn `/six_motor_driver` fehlt, ist der Treiber abgestürzt. Dann die
Fehlermeldung im Launch-Terminal lesen.

### RViz zeigt keine echte Position

Prüfen:

```bash
ros2 topic echo /joint_states
```

Wenn nichts kommt, läuft der Hardwaretreiber nicht oder der Port ist falsch.

### Servo außerhalb der Grenzen

Wenn ein Servo deaktiviert wird, steht er außerhalb seiner kalibrierten
Grenzen. Dann:

1. Roboter mechanisch in den sicheren Bereich bewegen.
2. Treiber neu starten.
3. Falls nötig Gelenk neu kalibrieren.

## 14. Wichtige Dateien

```text
six_motor_driver/six_motor_driver/six_motor_driver.py
six_motor_driver/config/six_motor_calibration.yaml
six_motor_bringup/six_motor_bringup/six_motor_slider.py
six_motor_bringup/config/saved_poses.yaml
six_motor_moveit_config/config/so101.srdf
six_motor_moveit_config/config/joint_limits.yaml
six_motor_moveit_config/launch/moveit.launch.py
lerobot_description/urdf/so101_base.xacro
```
