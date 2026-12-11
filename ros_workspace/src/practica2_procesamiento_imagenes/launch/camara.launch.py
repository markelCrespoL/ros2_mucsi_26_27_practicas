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
                "pixel_format": LaunchConfiguration("formato_pixel"),
                "framerate": LaunchConfiguration("fps"),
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
            DeclareLaunchArgument(
                "fps",
                default_value="10.0",
                # Con la cámara pasada a WSL por usbipd, a 30 FPS usb_cam da "Select timeout"
                description="Imágenes por segundo",
            ),
            DeclareLaunchArgument(
                "formato_pixel",
                # La imagen llega comprimida en MJPEG y usb_cam la publica en RGB. yuyv va sin
                # comprimir y pesa tanto que por usbipd también provoca "Select timeout"
                default_value="mjpeg2rgb",
                description="Formato de usb_cam (mjpeg2rgb o yuyv)",
            ),
            camara,
            visor,
        ]
    )
