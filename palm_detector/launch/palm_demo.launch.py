"""
Start detector and listener together.

ros2 launch palm_detector palm_demo.launch.py source:=0 show_window:=true
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('source', default_value='0',
                              description='camera index, video file or URL'),
        DeclareLaunchArgument('show_window', default_value='false'),
        Node(package='palm_detector', executable='palm_detector_node',
             output='screen',
             parameters=[{
                 'source': ParameterValue(LaunchConfiguration('source'),
                                          value_type=str),
                 'show_window': ParameterValue(
                     LaunchConfiguration('show_window'), value_type=bool),
             }]),
        Node(package='palm_listener', executable='palm_listener_node',
             output='screen'),
    ])
