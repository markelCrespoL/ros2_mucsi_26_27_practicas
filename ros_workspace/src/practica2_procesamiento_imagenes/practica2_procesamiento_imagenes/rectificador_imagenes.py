#!/usr/bin/python3
"""Nodo que corrige la distorsión de la cámara con los parámetros de calibración."""

from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
import rclpy
import yaml
from ament_index_python.packages import get_package_share_directory
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

TOPIC_IMAGEN = "/usb_cam/image_raw"
TOPIC_IMAGEN_RECTIFICADA = "/imagen_rectificada"
TAMANO_COLA = 10
NOMBRE_PAQUETE = "practica2_procesamiento_imagenes"
FICHERO_CALIBRACION = "calibracion_camara.yaml"

# alpha de getOptimalNewCameraMatrix: 0 recorta los bordes negros que deja la
# corrección (solo píxeles válidos); 1 conserva toda la imagen original.
ALPHA_RECORTE = 0.0


@dataclass
class Calibracion:
    """Parámetros intrínsecos de la cámara tal y como los guarda camera_calibration."""

    ancho: int
    alto: int
    matriz_camara: np.ndarray  # K, 3x3: focales y centro óptico en píxeles
    coeficientes_distorsion: np.ndarray  # D, modelo plumb_bob: k1, k2, p1, p2, k3

    @classmethod
    def desde_yaml(cls, ruta: Path) -> "Calibracion":
        """Lee el ost.yaml que genera camera_calibration."""
        with open(ruta, encoding="utf-8") as fichero:
            datos = yaml.safe_load(fichero)
        return cls(
            ancho=datos["image_width"],
            alto=datos["image_height"],
            matriz_camara=np.array(datos["camera_matrix"]["data"]).reshape(3, 3),
            coeficientes_distorsion=np.array(datos["distortion_coefficients"]["data"]),
        )


class RectificadorImagenes(Node):
    """Suscriptor que publica la imagen de la cámara sin distorsión."""

    def __init__(self) -> None:
        """Carga la calibración, precalcula la corrección y crea suscriptor y publicador."""
        super().__init__("rectificador_imagenes")
        ruta_por_defecto = Path(get_package_share_directory(NOMBRE_PAQUETE)) / "config" / FICHERO_CALIBRACION
        ruta_calibracion = Path(
            self.declare_parameter("ruta_calibracion", str(ruta_por_defecto)).value
        )
        topic_entrada: str = self.declare_parameter("topic_imagen", TOPIC_IMAGEN).value

        calibracion = Calibracion.desde_yaml(ruta_calibracion)
        self._mapa_x, self._mapa_y = self._calcular_mapas(calibracion)
        self.get_logger().info(f"Calibración cargada de {ruta_calibracion}")

        self._bridge = CvBridge()
        self._publicador = self.create_publisher(Image, TOPIC_IMAGEN_RECTIFICADA, TAMANO_COLA)
        self.create_subscription(Image, topic_entrada, self._callback_imagen, TAMANO_COLA)

    @staticmethod
    def _calcular_mapas(calibracion: Calibracion) -> tuple[np.ndarray, np.ndarray]:
        """Precalcula a qué píxel original corresponde cada píxel corregido.

        Es equivalente a cv2.undistort, pero hacer este cálculo una sola vez y
        aplicar luego cv2.remap en cada imagen es mucho más rápido.
        """
        tamano = (calibracion.ancho, calibracion.alto)
        nueva_matriz, _ = cv2.getOptimalNewCameraMatrix(
            calibracion.matriz_camara, calibracion.coeficientes_distorsion, tamano, ALPHA_RECORTE
        )
        return cv2.initUndistortRectifyMap(
            calibracion.matriz_camara,
            calibracion.coeficientes_distorsion,
            None,  # sin rotación: cámara monocular
            nueva_matriz,
            tamano,
            cv2.CV_32FC1,
        )

    def _callback_imagen(self, mensaje: Image) -> None:
        """Convierte la imagen con cv_bridge, la corrige y la vuelve a publicar."""
        imagen = self._bridge.imgmsg_to_cv2(mensaje, desired_encoding="bgr8")
        imagen_rectificada = cv2.remap(imagen, self._mapa_x, self._mapa_y, cv2.INTER_LINEAR)

        mensaje_salida = self._bridge.cv2_to_imgmsg(imagen_rectificada, encoding="bgr8")
        # Mismo instante y frame que la original para poder compararlas
        mensaje_salida.header = mensaje.header
        self._publicador.publish(mensaje_salida)


def main() -> None:
    """Ejecuta el nodo hasta Ctrl+C."""
    rclpy.init()
    nodo = RectificadorImagenes()
    try:
        rclpy.spin(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
