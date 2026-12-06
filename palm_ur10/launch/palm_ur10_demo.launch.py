"""
Detector + listener + palm_ur10. Start ur10_sim.launch.py first.

ros2 launch palm_ur10 palm_ur10_demo.launch.py show_window:=true
    source:=http://127.0.0.1:8090/stream.mjpg
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    palm_demo = os.path.join(get_package_share_directory('palm_detector'),
                             'launch', 'palm_demo.launch.py')
    return LaunchDescription([
        DeclareLaunchArgument('source', default_value='0'),
        DeclareLaunchArgument('show_window', default_value='false'),
        DeclareLaunchArgument('velocity_scaling', default_value='0.2'),
        IncludeLaunchDescription(
            PythonLaunchDescriptionSource(palm_demo),
            launch_arguments={
                'source': LaunchConfiguration('source'),
                'show_window': LaunchConfiguration('show_window'),
            }.items()),
        Node(package='palm_ur10', executable='palm_ur10_node', output='screen',
             parameters=[{'velocity_scaling': ParameterValue(
                 LaunchConfiguration('velocity_scaling'), value_type=float)}]),
    ])
