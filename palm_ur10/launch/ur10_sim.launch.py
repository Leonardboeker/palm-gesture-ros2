"""
UR10e with mock hardware + MoveIt 2 + RViz (or the real robot).

Simulation: ros2 launch palm_ur10 ur10_sim.launch.py
Real robot: add the arguments use_mock_hardware:=false robot_ip:=192.168.56.101
For palm_teleop add launch_servo:=true (starts MoveIt Servo).
"""
import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration


def include(pkg, name, args):
    path = os.path.join(get_package_share_directory(pkg), 'launch', name)
    return IncludeLaunchDescription(PythonLaunchDescriptionSource(path),
                                    launch_arguments=args.items())


def generate_launch_description():
    ur_type = LaunchConfiguration('ur_type')
    return LaunchDescription([
        DeclareLaunchArgument('ur_type', default_value='ur10e'),
        DeclareLaunchArgument('use_mock_hardware', default_value='true'),
        DeclareLaunchArgument('robot_ip', default_value='0.0.0.0'),
        DeclareLaunchArgument('rviz', default_value='true'),
        DeclareLaunchArgument('launch_servo', default_value='false'),
        include('ur_robot_driver', 'ur_control.launch.py', {
            'ur_type': ur_type,
            'robot_ip': LaunchConfiguration('robot_ip'),
            'use_mock_hardware': LaunchConfiguration('use_mock_hardware'),
            'launch_rviz': 'false',
        }),
        include('ur_moveit_config', 'ur_moveit.launch.py', {
            'ur_type': ur_type,
            'launch_rviz': LaunchConfiguration('rviz'),
            'launch_servo': LaunchConfiguration('launch_servo'),
        }),
    ])
