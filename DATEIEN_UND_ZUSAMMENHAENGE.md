# Dateien und Zusammenhänge im 6-Motor-System

Stand: 29. Juni 2026

Dieser Ordner enthält ein ROS-2-System für den SO-101 mit sechs ST3215-Servos.
Der wichtigste Datenfluss ist:

```text
ST3215-Servos
  -> six_motor_driver
  -> /joint_states
  -> RViz / MoveIt / Slider
```

## Ordnerübersicht

```text
six_motor_system/
├── SIX_MOTOR_TUTORIAL.md
├── MOVEIT_TUTORIAL.md
├── DATEIEN_UND_ZUSAMMENHAENGE.md
├── six_motor_driver/
├── six_motor_bringup/
├── six_motor_moveit_config/
├── lerobot_description/
├── six_motor_description/
├── six_motor_gazebo/
└── st3215_moveit_demo/
```

Für die aktuelle Arbeit sind hauptsächlich diese Pakete relevant:

- `six_motor_driver`
- `six_motor_bringup`
- `six_motor_moveit_config`
- `lerobot_description`

`six_motor_description`, `six_motor_gazebo` und `st3215_moveit_demo` sind ältere
oder ergänzende Testpakete. Gazebo ist aktuell nicht Teil des normalen
Workflows.

## `six_motor_driver`

Dieses Paket spricht direkt mit den ST3215-Servos über den seriellen USB-Port.

Wichtige Dateien:

```text
six_motor_driver/
├── package.xml
├── setup.py
├── config/six_motor_calibration.yaml
└── six_motor_driver/
    ├── six_motor_driver.py
    ├── six_motor_position_reader.py
    ├── show_six_positions.py
    ├── calibrate_six_endpoints.py
    ├── configure_servo_id.py
    └── print_moveit_limits.py
```

### `six_motor_driver.py`

Der Haupttreiber.

Er macht vier Dinge:

1. öffnet den seriellen Port,
2. liest die Kalibrierung,
3. veröffentlicht echte Gelenkzustände auf `/joint_states`,
4. nimmt MoveIt-/Slider-Befehle über
   `/six_motor_controller/follow_joint_trajectory` an.

Direkte Verbindungen:

- liest `config/six_motor_calibration.yaml`,
- wird von `six_motor_bringup` gestartet,
- wird von `six_motor_moveit_config` gestartet,
- veröffentlicht `/six_motor/positions_steps`,
- veröffentlicht `/six_motor/active_mask`,
- veröffentlicht `/joint_states`.

### `six_motor_calibration.yaml`

Die wichtigste Konfigurationsdatei für die echte Hardware.

Sie enthält pro Gelenk:

- Servo-ID,
- ROS-Gelenkname,
- untere Rohwertgrenze,
- obere Rohwertgrenze,
- Nullposition,
- Drehrichtung,
- Sicherheitsabstand zu den Endpositionen.

Diese Datei entscheidet, wie Servo-Schritte in ROS-Winkel umgerechnet werden.
Wenn RViz und echter Roboter nicht zusammenpassen, ist diese Datei der erste
Ort, an dem man nachsieht.

### `calibrate_six_endpoints.py`

Interaktives Kalibrierprogramm.

Damit werden Endpositionen und Nullpositionen der Servos gespeichert.
Einzelne Gelenke können nachträglich neu kalibriert werden.

### `configure_servo_id.py`

Ändert die ID eines einzelnen ST3215-Servos.

Wichtig: Beim Ändern einer Servo-ID darf nur dieser eine Servo angeschlossen
sein.

### `show_six_positions.py` und `six_motor_position_reader.py`

Diese Programme dienen zum reinen Auslesen der Motorpositionen, ohne MoveIt.

## `six_motor_bringup`

Dieses Paket startet sinnvolle Kombinationen aus Treiber, Slider und RViz.

Wichtige Dateien:

```text
six_motor_bringup/
├── package.xml
├── setup.py
├── config/saved_poses.yaml
├── launch/
│   ├── six_motor_slider.launch.py
│   └── so101_rviz.launch.py
└── six_motor_bringup/
    ├── six_motor_slider.py
    ├── save_current_pose.py
    └── sync_moveit_poses.py
```

### `six_motor_slider.launch.py`

Startet:

- `six_motor_driver`,
- das Sliderfenster.

Typischer Start:

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py port:=$PORT
```

### `six_motor_slider.py`

Das PyQt-Sliderpanel für die echte Hardware.

Die Slider:

- starten bei der aktuell gemessenen Motorposition,
- zeigen Rohschritte an,
- zeigen zusätzlich die Abweichung von der Mitte in Grad,
- senden Zielpositionen an den Action-Server des Treibers.

### `so101_rviz.launch.py`

Startet RViz mit dem SO-101-Modell.

Ohne Hardware:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py
```

Mit Hardware:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py use_hardware:=true port:=$PORT
```

Mit Hardware und Slider:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py use_hardware:=true use_slider:=true port:=$PORT
```

### `save_current_pose.py`

Liest die aktuelle Roboterstellung aus `/joint_states` und speichert sie unter
einem Namen in:

```text
six_motor_bringup/config/saved_poses.yaml
```

Beispiel:

```bash
ros2 run six_motor_bringup save_current_pose pickup_start
```

### `sync_moveit_poses.py`

Überträgt die gespeicherten Posen aus `saved_poses.yaml` in die MoveIt-SRDF:

```text
six_motor_moveit_config/config/so101.srdf
```

Danach muss `six_motor_moveit_config` neu gebaut und MoveIt neu gestartet
werden.

## `six_motor_moveit_config`

Dieses Paket enthält die MoveIt-Konfiguration.

Wichtige Dateien:

```text
six_motor_moveit_config/
├── package.xml
├── launch/moveit.launch.py
└── config/
    ├── so101.srdf
    ├── joint_limits.yaml
    ├── kinematics.yaml
    ├── moveit_controllers.yaml
    └── ompl_planning.yaml
```

### `moveit.launch.py`

Startet MoveIt, RViz und normalerweise auch den echten `six_motor_driver`.

Typischer Start:

```bash
ros2 launch six_motor_moveit_config moveit.launch.py port:=$PORT
```

Direkte Verbindungen:

- lädt das SO-101-URDF aus `lerobot_description`,
- lädt `so101.srdf`,
- lädt `joint_limits.yaml`,
- startet `six_motor_driver`,
- verbindet MoveIt mit `/six_motor_controller/follow_joint_trajectory`.

### `so101.srdf`

Beschreibt MoveIt-Gruppen und benannte Zielpositionen.

Wichtige Inhalte:

- Gruppe `so101_arm`,
- gespeicherte Zustände wie `zero`, `small_test` und eigene Posen.

### `joint_limits.yaml`

Enthält MoveIt-Grenzen für Gelenke.

Wenn MoveIt ein Gelenk weiter drehen lässt als gewünscht, muss hier und in der
URDF/Kalibrierung geprüft werden, ob die Grenzen zusammenpassen.

## `lerobot_description`

Dieses Paket enthält die SO-101-Beschreibung, also die visuelle und kinematische
Struktur des Roboters.

Wichtige Dateien:

```text
lerobot_description/
├── package.xml
├── launch/display.launch.py
├── rviz/display.rviz
└── urdf/
    ├── so101.urdf.xacro
    ├── so101_base.xacro
    └── so101_ros2_control.xacro
```

### `so101.urdf.xacro`

Einstiegspunkt für das vollständige Robotermodell.

### `so101_base.xacro`

Definiert Links, Gelenke, Achsen, Ursprungspunkte und visuelle Meshes.

Wenn ein Gelenk in RViz falsch herum dreht, liegt die Ursache meist hier oder
in der Kalibrierungsrichtung in `six_motor_calibration.yaml`.

### `so101_ros2_control.xacro`

Beschreibt die ros2_control-Schnittstellen.

Für die aktuelle Python-Steuerung ist diese Datei weniger zentral als
`six_motor_driver.py`, aber sie bleibt wichtig, falls später wieder ein echter
ros2_control-Hardware-Controller gebaut wird.

## Typische Befehle

Workspace bauen:

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select \
  lerobot_description \
  six_motor_driver \
  six_motor_bringup \
  six_motor_moveit_config
source install/setup.bash
```

Port finden:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
export PORT=/dev/ttyACM1
```

Positionen auslesen:

```bash
ros2 launch six_motor_driver read_six_positions.launch.py port:=$PORT
```

Slider starten:

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py port:=$PORT
```

RViz mit Hardware und Slider:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py \
  use_hardware:=true use_slider:=true port:=$PORT
```

MoveIt starten:

```bash
ros2 launch six_motor_moveit_config moveit.launch.py port:=$PORT
```

Pose speichern:

```bash
ros2 run six_motor_bringup save_current_pose meine_pose
ros2 run six_motor_bringup sync_moveit_poses
colcon build --packages-select six_motor_moveit_config six_motor_bringup
source install/setup.bash
```

## Fehlersuche

### Port falsch

Wenn `/dev/ttyACM0` nicht existiert, prüfen:

```bash
ls /dev/ttyACM* /dev/ttyUSB* 2>/dev/null
```

Dann mit dem richtigen Port starten.

### Keine Positionen in RViz

Prüfen:

```bash
ros2 topic echo /joint_states
```

Wenn nichts erscheint, läuft der Treiber nicht oder der USB-Port ist falsch.

### Slider wartet auf Controller

Prüfen:

```bash
ros2 action list | grep six_motor
ros2 node list
```

Erwartet:

```text
/six_motor_controller/follow_joint_trajectory
/six_motor_driver
```

### MoveIt plant, aber Hardware bewegt nicht

Prüfen:

```bash
ros2 action list | grep six_motor
ros2 topic echo /joint_states
```

Wenn der Action-Server fehlt, ist `six_motor_driver` nicht aktiv.

## Namenskonvention

Alle aktiven Pakete und Befehle heißen jetzt `six_motor_*`.

Frühere Ein-Motor-Namen sollen nicht mehr verwendet werden.
