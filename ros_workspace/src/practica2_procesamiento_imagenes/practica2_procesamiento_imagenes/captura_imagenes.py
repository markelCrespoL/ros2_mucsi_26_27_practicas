#!/usr/bin/python3
"""Nodo que se suscribe a la cámara y guarda N imágenes seguidas distintas entre sí."""

from pathlib import Path

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from rclpy.node import Node
from sensor_msgs.msg import Image

TOPIC_IMAGEN = "/usb_cam/image_raw"
TAMANO_COLA = 10
NUMERO_IMAGENES = 10

# Diferencia media por píxel (escala de grises 0-255) a partir de la cual una
# imagen se considera distinta de la anterior. El ruido del sensor con la
# escena quieta ronda 1-3, así que 8 exige que algo se haya movido de verdad.
UMBRAL_DIFERENCIA = 8.0

# Carpeta compartida con el host: las imágenes se pueden ver desde fuera
DIRECTORIO_IMAGENES = Path.home() / "ros_workspace" / "imagenes_capturadas"


class CapturaImagenes(Node):
    """Suscriptor que almacena imágenes de la cámara descartando las repetidas.

    Una imagen solo se guarda si difiere lo suficiente de la última guardada.
    Al llegar a ``numero_imagenes`` el nodo marca ``terminado`` para que el
    programa principal lo cierre.
    """

    def __init__(self) -> None:
        """Declara los parámetros, crea la carpeta de salida y se suscribe al topic."""
        super().__init__("captura_imagenes")
        # Parámetros ROS para poder cambiarlos con --ros-args -p sin tocar el código
        topic: str = self.declare_parameter("topic_imagen", TOPIC_IMAGEN).value
        self._numero_imagenes: int = self.declare_parameter(
            "numero_imagenes", NUMERO_IMAGENES
        ).value
        self._umbral_diferencia: float = self.declare_parameter(
            "umbral_diferencia", UMBRAL_DIFERENCIA
        ).value
        self._directorio = Path(
            self.declare_parameter("directorio", str(DIRECTORIO_IMAGENES)).value
        )
        self._directorio.mkdir(parents=True, exist_ok=True)

        self._bridge = CvBridge()
        # Se compara en grises: el color no aporta para saber si la escena cambió
        self._ultima_guardada_gris: np.ndarray | None = None
        self._imagenes_guardadas: int = 0
        self.terminado: bool = False

        self.create_subscription(Image, topic, self._callback_imagen, TAMANO_COLA)
        self.get_logger().info(
            f"Esperando imágenes en {topic}. Mueve la cámara o la escena entre capturas."
        )

    def _callback_imagen(self, mensaje: Image) -> None:
        """Convierte el mensaje a OpenCV y lo guarda si es distinto del anterior."""
        if self.terminado:
            return

        imagen = self._bridge.imgmsg_to_cv2(mensaje, desired_encoding="bgr8")
        imagen_gris = cv2.cvtColor(imagen, cv2.COLOR_BGR2GRAY)

        if not self._es_distinta(imagen_gris):
            return

        self._imagenes_guardadas += 1
        ruta = self._directorio / f"imagen_{self._imagenes_guardadas:02d}.png"
        cv2.imwrite(str(ruta), imagen)
        self._ultima_guardada_gris = imagen_gris
        self.get_logger().info(
            f"Guardada {ruta.name} ({self._imagenes_guardadas}/{self._numero_imagenes})"
        )

        if self._imagenes_guardadas >= self._numero_imagenes:
            self.get_logger().info(f"Captura completa en {self._directorio}")
            self.terminado = True

    def _es_distinta(self, imagen_gris: np.ndarray) -> bool:
        """Indica si la imagen difiere de la última guardada más que el umbral.

        La primera imagen siempre se acepta porque no hay con qué comparar.
        """
        if self._ultima_guardada_gris is None:
            return True
        diferencia_media = float(np.mean(cv2.absdiff(imagen_gris, self._ultima_guardada_gris)))
        return diferencia_media > self._umbral_diferencia


def main() -> None:
    """Ejecuta el nodo hasta que ha guardado todas las imágenes."""
    rclpy.init()
    nodo = CapturaImagenes()
    try:
        while rclpy.ok() and not nodo.terminado:
            rclpy.spin_once(nodo)
    except KeyboardInterrupt:
        pass
    finally:
        nodo.destroy_node()
        rclpy.try_shutdown()


if __name__ == "__main__":
    main()
