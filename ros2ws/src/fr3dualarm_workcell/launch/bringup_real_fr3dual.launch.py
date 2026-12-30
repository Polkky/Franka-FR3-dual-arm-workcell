#  This is the 'bringup' launch for the robots, which is run on each PC
# it initializes the control, joint state publishing, etc. properties.
# This is a modified version of franka.launch.py from franka_ros2.

import os
from ament_index_python.packages import get_package_share_directory
import xacro
from launch_ros.actions import Node
from launch.actions import Shutdown, DeclareLaunchArgument, IncludeLaunchDescription, OpaqueFunction
from launch.substitutions import PathJoinSubstitution, LaunchConfiguration
from launch import LaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare


def launch_setup(context):
    robot_type = 'fr3'
    load_gripper = 'true'
    robot_ip = LaunchConfiguration('robot_ip').perform(context)
    namespace = LaunchConfiguration('namespace').perform(context)
    arm_prefix = LaunchConfiguration('arm_prefix').perform(context)
    use_fake_hardware = 'false'
    fake_sensor_commands = 'false'

    # use the franka_ros2 urdf, each PC controls one robot so bringup only one
    fr3_xacro_file = os.path.join(
        get_package_share_directory('franka_bringup'),
        'urdf',
        'franka_arm.urdf.xacro'
    )

    fr3_desc_config = xacro.process_file(
        fr3_xacro_file,
        mappings={
            'robot_type': robot_type,
            'hand': load_gripper,
            'robot_ip': robot_ip,
            'arm_prefix': arm_prefix,
            'use_fake_hardware': use_fake_hardware,
            'fake_sensor_commands': fake_sensor_commands
        }
    )
    fr3_desc = {'robot_description': fr3_desc_config.toxml()}

    # make own (single arm) one if want to change something
    arm_controller = os.path.join(
        get_package_share_directory('fr3dualarm_workcell'),
        'config',
        'real_fr3dual_controllers.yaml'
    )

    nodes = [
        Node(
            package = 'robot_state_publisher',
            executable = 'robot_state_publisher',
            namespace = namespace,
            output = 'screen',
            parameters = [fr3_desc],
        ),
        Node(
            package = 'controller_manager',
            executable = 'ros2_control_node',
            namespace = namespace,
            parameters = [
                arm_controller,
                #{'robot_type': robot_type},
                #{'load_gripper': load_gripper == 'true'},
                #{'arm_prefix': arm_prefix},
            ],
            output = 'screen',
            on_exit = Shutdown()
        ),
        # spawn the arm controllers like in the simulation
        Node(
            package = 'controller_manager',
            executable = 'spawner',
            namespace = namespace,
            arguments = [f'{arm_prefix}_fr3_arm_controller', '--param-file', arm_controller,
                        '--controller-manager-timeout', '60',
                        '--service-call-timeout', '30',
                        '--controller-ros-args',
                        f'--remap {arm_prefix}_fr3_arm_controller/follow_joint_trajectory:=/{arm_prefix}_fr3_arm_controller/follow_joint_trajectory'],
            output = 'screen'
        ),
        # keep source topics the same for joint_state_publisher and broadcaster spawner
        Node(
            package = 'joint_state_publisher',
            executable = 'joint_state_publisher',
            namespace = namespace,
            parameters = [{'source_list': ['franka/joint_states', 'franka_gripper/joint_states'], 'rate': 30}],
            remappings = [('joint_states', '/joint_states')],
            output = 'screen'
        ),
        Node(
            package = 'controller_manager',
            executable = 'spawner',
            namespace = namespace,
            arguments = ['joint_state_broadcaster', '--controller-ros-args',
            '--remap joint_states:=franka/joint_states'],
            output = 'screen'
        ),
        IncludeLaunchDescription(PythonLaunchDescriptionSource(
            PathJoinSubstitution([FindPackageShare('franka_gripper'), 'launch', 'gripper.launch.py'])
            ),
            launch_arguments = {
                'namespace': namespace,
                'robot_ip': robot_ip,
                'use_fake_hardware': use_fake_hardware
            }.items()
        )
    ]
    # franka robot state broadcaster is not strictly needed and can apparently cause issues so it has been omitted
    # see franka.launch.py if it needs to be added back

    return nodes

def generate_launch_description():
    return LaunchDescription([
        # ARGUMENT DECLARATIONS
        DeclareLaunchArgument(
            'robot_ip',
            default_value = 'dont-care',     # keep dont-care, just remember to actually give an ip for real robots
            description = 'IP address'),
        DeclareLaunchArgument(
            'namespace',
            default_value = '',
            description = 'Namespace'),
        DeclareLaunchArgument(
            'arm_prefix',
            default_value = 'none',         # need to give either left or right
            description = 'Prefix for arm (left / right)'),

        OpaqueFunction(function=launch_setup)
    ])