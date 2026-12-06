"""
Detector + palm_teleop. Start the sim with Servo first.

ros2 launch palm_ur10 ur10_sim.launch.py launch_servo:=true
ros2 launch palm_teleop palm_teleop_demo.launch.py show_window:=true
    source:=http://127.0.0.1:8090/stream.mjpg
"""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument('source', default_value='0'),
        DeclareLaunchArgument('show_window', default_value='false'),
        DeclareLaunchArgument('max_speed', default_value='0.15'),
        Node(package='palm_detector', executable='palm_detector_node',
             output='screen',
             parameters=[{
                 'source': LaunchConfiguration('source'),
                 'show_window': ParameterValue(
                     LaunchConfiguration('show_window'), value_type=bool)}]),
        Node(package='palm_teleop', executable='palm_teleop_node',
             output='screen',
             parameters=[{'max_speed': ParameterValue(
                 LaunchConfiguration('max_speed'), value_type=float)}]),
    ])
