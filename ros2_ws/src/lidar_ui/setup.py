from setuptools import find_packages, setup

package_name = 'lidar_ui'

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
    description='PyQt5 control dashboard for the Trailblazer robot',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
        'lidar_ui = lidar_ui.gui_app:main',
        ],
    },
)
