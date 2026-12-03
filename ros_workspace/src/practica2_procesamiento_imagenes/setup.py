from glob import glob

from setuptools import find_packages, setup

package_name = 'practica2_procesamiento_imagenes'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
        ('share/' + package_name + '/config', glob('config/*.yaml')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Xabat',
    maintainer_email='xabatmaortua@gmail.com',
    description='Ingesta, calibración y procesamiento de imágenes de una cámara USB',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'captura_imagenes = practica2_procesamiento_imagenes.captura_imagenes:main',
            'rectificador_imagenes = practica2_procesamiento_imagenes.rectificador_imagenes:main',
        ],
    },
)
