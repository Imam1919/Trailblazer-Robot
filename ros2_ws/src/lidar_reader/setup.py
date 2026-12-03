from setuptools import find_packages, setup

package_name = 'lidar_reader'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='imam',
    maintainer_email='imam@todo.todo',
    description='Trailblazer robot behaviours: LiDAR obstacle avoidance and QR-code object following',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
    'console_scripts': [
        'qr_code_follower = lidar_reader.qr_code_follower:main',
        'lidar_steering = lidar_reader.lidar_steering:main',
        'lidar_obstacle_avoidance = lidar_reader.lidar_obstacle_avoidance:main',
        'lidar_angles = lidar_reader.lidar_angles:main',
    ],
},
)
