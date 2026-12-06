from setuptools import find_packages, setup

package_name = 'palm_detector'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', ['launch/palm_demo.launch.py']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Leonard Boeker',
    maintainer_email='leonardboeker@users.noreply.github.com',
    description='Webcam palm open/closed detector (MediaPipe) publishing /palm_state',
    license='MIT',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'palm_detector_node = palm_detector.palm_detector_node:main'
        ],
    },
)
