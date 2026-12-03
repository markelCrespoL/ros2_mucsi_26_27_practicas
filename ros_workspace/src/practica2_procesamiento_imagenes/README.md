# practica2_procesamiento_imagenes (Práctica 2)

Ingesta, calibración y corrección de imágenes de una cámara USB con ROS 2 Jazzy y OpenCV.

| Pieza | Qué hace |
|---|---|
| `launch/camara.launch.py` | Publica la cámara con `usb_cam` en `/usb_cam/image_raw` y la muestra en `rqt_image_view` |
| `captura_imagenes` | Se suscribe a la cámara y guarda 10 imágenes seguidas **distintas entre sí** en `~/ros_workspace/imagenes_capturadas/` |
| `camera_calibration` | Calcula los parámetros intrínsecos → `config/calibracion_camara.yaml` |
| `rectificador_imagenes` | Convierte cada `Image` con `cv_bridge`, corrige la distorsión con OpenCV y publica `/imagen_rectificada` |

## Requisitos

- La cámara tiene que ser visible en el contenedor (`ls /dev/video*`). En Windows el perfil noVNC no monta `/dev`: usar el Linux del laboratorio con `./lab.sh iniciar --lab`.
- `camera_calibration` no viene en la imagen:
  ```bash
  sudo apt update && sudo apt install -y ros-jazzy-camera-calibration
  ```
- Un tablero de ajedrez (impreso o en una pantalla) del que conozcamos el número de esquinas interiores y el lado del cuadrado.

## Compilar

```bash
cd ~/ros_workspace && colcon build --packages-select practica2_procesamiento_imagenes && source install/setup.bash
```

## 1. Publicar la cámara

```bash
ros2 launch practica2_procesamiento_imagenes camara.launch.py dispositivo:=/dev/video0
```

## 2. Capturar 10 imágenes distintas

En otra terminal, con la cámara publicando:

```bash
ros2 run practica2_procesamiento_imagenes captura_imagenes
```

Una imagen solo se guarda si su diferencia media en grises con la última guardada supera `umbral_diferencia` (8 por defecto). El ruido de la cámara con la escena quieta no llega a ese valor, así que hay que mover la cámara o algo de la escena entre capturas. El nodo termina solo al guardar la décima.

Parámetros: `topic_imagen`, `numero_imagenes`, `umbral_diferencia`, `directorio` (`--ros-args -p nombre:=valor`).

## 3. Calibrar

Con la cámara publicando (`--size` = esquinas **interiores** del tablero, `--square` = lado en metros):

```bash
ros2 run camera_calibration cameracalibrator --size 8x6 --square 0.025 --ros-args -r image:=/usb_cam/image_raw -p camera:=/usb_cam
```

Mover el tablero por toda la imagen (cerca, lejos, esquinas, inclinado) hasta que las barras X, Y, Size y Skew estén en verde, pulsar **CALIBRATE** y después **SAVE**. Se genera `/tmp/calibrationdata.tar.gz`; extraer el `ost.yaml` y copiarlo al paquete:

```bash
cd /tmp && tar -xzf calibrationdata.tar.gz ost.yaml && cp ost.yaml ~/ros_workspace/src/practica2_procesamiento_imagenes/config/calibracion_camara.yaml
```

Volver a compilar para que se instale el yaml.

## 4. Aplicar la calibración

```bash
ros2 run practica2_procesamiento_imagenes rectificador_imagenes
```

Para comparar, abrir `rqt_image_view` con `/usb_cam/image_raw` y `/imagen_rectificada`: las líneas rectas que se veían curvas cerca de los bordes deben salir rectas. Otra calibración se puede pasar con `-p ruta_calibracion:=/ruta/al/fichero.yaml`.

Los parámetros se cargan una vez y con ellos se precalcula el mapa de corrección (`cv2.initUndistortRectifyMap`). Luego cada imagen solo necesita un `cv2.remap`, que da el mismo resultado que `cv2.undistort` pero sin recalcular nada en cada fotograma.

## Comprobar las conexiones

```bash
ros2 run rqt_graph rqt_graph
```
