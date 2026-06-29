# 5. Gesamtsystem starten

Dieses Paket enthält keine Robotergeometrie und keinen Motortreiber. Es
verbindet nur die anderen Pakete.

## Drei Betriebsarten

### Drei echte Motoren mit Schiebereglern und RViz

```bash
ros2 launch six_motor_bringup hardware_slider.launch.py \
  port:=/dev/ttyACM0
```

Dieser Modus verwendet weder MoveIt noch Gazebo. Beim Loslassen eines Reglers
werden alle drei Sollwerte gesendet. RViz folgt den gemessenen
`/joint_states`.

Vor dem Öffnen des Action-Servers fahren alle drei echten Servos automatisch
und langsam auf die Mittelstellung `2048`.

### Drei echte Motoren

```bash
ros2 launch six_motor_bringup real.launch.py port:=/dev/ttyACM0
```

MoveIt sendet an:

```text
/real_motor_controller/follow_joint_trajectory
```

### Nur Gazebo

```bash
ros2 launch six_motor_bringup sim.launch.py
```

MoveIt sendet an:

```text
/sim_motor_controller/follow_joint_trajectory
```

### Echte und digitale Drei-Motor-Kette gleichzeitig

```bash
ros2 launch six_motor_bringup mirror.launch.py port:=/dev/ttyACM0
```

MoveIt sendet an den Verteiler:

```text
/motor_controller/follow_joint_trajectory
```

Der Verteiler sendet dieselbe Trajektorie parallel an:

```text
/real_motor_controller/follow_joint_trajectory
/sim_motor_controller/follow_joint_trajectory
```

Im Spiegelmodus ist die reale Messung auf `/joint_states` die maßgebliche
Position für MoveIt und RViz. Gazebos Messung liegt getrennt auf
`/sim/joint_states`, damit sich zwei Publisher nicht gegenseitig stören.

Alle Hardware-Launchdateien akzeptieren `servo_id_1`, `servo_id_2` und
`servo_id_3`; die Standardwerte sind 1, 2 und 3. Zusätzlich stehen
`center_on_start` (Standard `true`) und `center_speed_steps_s` (Standard
`250`) zur Verfügung.

## Sechs kalibrierte Motoren mit Slidern

Nach dem Erfassen der sechs Endpositionen:

```bash
ros2 launch six_motor_bringup six_motor_slider.launch.py \
  port:=/dev/ttyACM0
```

Der Controller prüft zunächst die Servos, setzt alle aktiven Motoren auf ihre
aktuelle Halteposition und gibt danach die Slider frei. Die Slider springen
beim Start einmalig auf die aktuell gemessene Roboterposition.
Jeder Slider läuft danach von einer sicheren Grenze zur anderen; diese Grenzen
liegen standardmäßig 10 Schritte innerhalb der mechanischen Maximalpositionen.
Grenzen, Sollposition und Istposition werden als ST3215-Schritte angezeigt.
Nur die Istposition zeigt zusätzlich die Abweichung von der gespeicherten
RViz-Nullposition in Grad.
Beim Loslassen eines Sliders wird nur dieser eine Motor bewegt; der
Mittelpunkt-Button bewegt alle aktiven Motoren zur gespeicherten
RViz-Nullposition. Dieser Modus benötigt noch keine URDF.
Nicht bewegte Motoren bleiben dabei unter Haltemoment.

Falls ein Servo beim Start außerhalb seiner Grenzen steht oder nicht lesbar
ist, wird nur dieser Servo deaktiviert. Sein Slider bleibt gesperrt, die
übrigen Motoren können weiter bewegt werden.

## SO-101 in RViz anzeigen

Nur das digitale Modell mit GUI-Reglern:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py
```

Echter Roboter in RViz:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py \
  use_hardware:=true port:=/dev/ttyACM0
```

Echter Roboter plus Sliderpanel:

```bash
ros2 launch six_motor_bringup so101_rviz.launch.py \
  use_hardware:=true use_slider:=true port:=/dev/ttyACM0
```
