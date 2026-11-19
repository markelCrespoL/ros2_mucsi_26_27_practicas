"""Publica las imágenes de la cámara USB con usb_cam y las muestra en rqt_image_view."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

ANCHO_IMAGEN_PX = 640
ALTO_IMAGEN_PX = 480
TOPIC_IMAGEN = "/usb_cam/image_raw"


def generate_launch_description() -> LaunchDescription:
    """Lanza el driver de la cámara (publicador) y un visor del topic de imagen."""
    dispositivo = LaunchConfiguration("dispositivo")

    camara = Node(
        package="usb_cam",
        executable="usb_cam_node_exe",
        name="usb_cam",
        namespace="usb_cam",
        output="screen",
        parameters=[
            {
                "video_device": dispositivo,
                "image_width": ANCHO_IMAGEN_PX,
                "image_height": ALTO_IMAGEN_PX,
                # yuyv lo soportan casi todas las webcams; mjpeg falla en algunas
                "pixel_format": "yuyv",
                "camera_frame_id": "usb_cam",
                "io_method": "mmap",
            }
        ],
    )

    visor = Node(
        package="rqt_image_view",
        executable="rqt_image_view",
        name="visor_imagen",
        output="screen",
        arguments=[TOPIC_IMAGEN],
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument(
                "dispositivo",
                default_value="/dev/video0",
                description="Dispositivo de la cámara (ls /dev/video*)",
            ),
            camara,
            visor,
        ]
    )
