from glob import glob

from setuptools import find_packages, setup

package_name = 'palm_teleop'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Leonard Boeker',
    maintainer_email='267180858+Leonardboeker@users.noreply.github.com',
    description='Steer the UR10e tool live with the palm through MoveIt Servo',
    license='MIT',
    extras_require={'test': ['pytest']},
    entry_points={
        'console_scripts': [
            'palm_teleop_node = palm_teleop.palm_teleop_node:main'
        ],
    },
)
