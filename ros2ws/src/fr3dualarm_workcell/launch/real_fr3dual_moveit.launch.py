#  This launch file handles moveit and gazebo. Needs the bringup_real_fr3dual.launch.py running in the background.

import os
from ament_index_python.packages import get_package_share_directory
import xacro
from launch_ros.actions import Node
from launch.actions import Shutdown, DeclareLaunchArgument, RegisterEventHandler, IncludeLaunchDescription, ExecuteProcess
from launch.substitutions import PathJoinSubstitution, LaunchConfiguration
from launch import LaunchDescription
import yaml
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.substitutions import FindPackageShare


# load_yaml function from moveit.launch.py (franka_ros2/franka_fr3_moveit_config)
# needed to utilize yaml configs correctly
def load_yaml(package_name, file_path):
    package_path = get_package_share_directory(package_name)
    absolute_file_path = os.path.join(package_path, file_path)

    try:
        with open(absolute_file_path, 'r') as file:
            return yaml.safe_load(file)
    except EnvironmentError:  # parent of IOError, OSError *and* WindowsError where available
        return None

def launch_setup(context):
    robot_type = 'fr3'
    load_gripper = 'true'
    franka_hand = 'franka_hand'
    use_fake_hardware = 'false'  # keep these in but as false since the launch is based on simulation
    fake_sensor_commands = 'false'
    controller_name = ''  # used in gazebo
    namespace = ''

    #robot_ip_left = '172.16.0.02'
    #robot_ip_right = '172.16.0.21'

    fr3_xacro_file = os.path.join(
        get_package_share_directory('fr3dualarm_workcell'),
        'urdf',
        'fr3dual.urdf.xacro'    # urdf should work but won't be the same as gazebo xacro
    )
    gz_world_file = os.path.join(
        get_package_share_directory('fr3dualarm_workcell'),
        'worlds',
        'workcell.sdf'
    )
    os.environ['GZ_SIM_RESOURCE_PATH'] = os.path.dirname(
        get_package_share_directory('franka_description'))
    gz_world = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'),
                'launch',
                'gz_sim.launch.py',
            ])
        ),
        launch_arguments = {'gz_args': f'-r {gz_world_file}'}.items(),
    )

    fr3_desc_config = xacro.process_file(
        fr3_xacro_file,
        mappings={
            'robot_type': robot_type,
            'hand': load_gripper,
            'ee_id': franka_hand,
            #'robot_ip': robot_ip, # unused (?)
            'left_prefix': 'left',
            'right_prfeix': 'right',
            #'use_fake_hardware': use_fake_hardware, # unused (?)
            #'fake_sensor_commands': fake_sensor_commands # unused (?)
        }
    )
    fr3_desc = {'robot_description': fr3_desc_config.toxml()}

    fr3_semantic_xacro_file = os.path.join(
        get_package_share_directory('fr3dualarm_workcell'),
        'urdf',
        'fr3dual.srdf.xacro'
    )
    fr3_semantic_desc_config = xacro.process_file(
        fr3_semantic_xacro_file,
        mappings={
            'hand': load_gripper,
            'ee_id': franka_hand,
        }
    )
    fr3_desc_semantic = {'robot_description_semantic': fr3_semantic_desc_config.toxml()}

    # dual .yaml configs are the same as single arm franka_ros2 except with separate left/right definitions
    kinematics_yaml = load_yaml('fr3dualarm_workcell', 'config/fr3dual_kinematics.yaml')
    kinematics_config = {
        'robot_description_kinematics': kinematics_yaml
    }

    # joint velocities/accelerations may need to be lowered significantly for real robots
    joint_limits_yaml = load_yaml('fr3dualarm_workcell', 'config/fr3dual_jointlimits.yaml')
    joint_limits_config = {
        'robot_description_planning': joint_limits_yaml
    }

    ompl_planning_pipeline_config = {
        'move_group': {
            'planning_plugins': ['ompl_interface/OMPLPlanner'],
            'request_adapters': [
                'default_planning_request_adapters/ResolveConstraintFrames',
                'default_planning_request_adapters/ValidateWorkspaceBounds',
                'default_planning_request_adapters/CheckStartStateBounds',
                'default_planning_request_adapters/CheckStartStateCollision',
            ],
            'response_adapters': [
                'default_planning_response_adapters/AddTimeOptimalParameterization',
                'default_planning_response_adapters/ValidateSolution',
                'default_planning_response_adapters/DisplayMotionPath',
            ],
            'start_state_max_bounds_error': 0.1,
        }
    }
    ompl_planning_yaml = load_yaml('fr3dualarm_workcell', 'config/fr3dual_omplplan.yaml')
    ompl_planning_pipeline_config['move_group'].update(ompl_planning_yaml)


    # own rviz file for a couple of small changes just in case
    rviz_path = os.path.join(
        get_package_share_directory('fr3dualarm_workcell'),
        'rviz',
        'fr3dual_moveit.rviz'
    )
    rviz_node = Node(
        package = 'rviz2',
        executable = 'rviz2',
        name = 'rviz2',
        output = 'log',
        arguments = ['-d', rviz_path],
        parameters = [fr3_desc, fr3_desc_semantic, ompl_planning_pipeline_config, kinematics_config,
                     {'use_sim_time': False}],
    )

    trajectory = {'moveit_manage_controllers': True, 'trajectory_execution.allowed_execution_duration_scaling': 1.2,
                'trajectory_execution.allowed_goal_duration_margin': 0.5, 'trajectory_execution.allowed_start_tolerance': 0.01,}
    planning_scene_monitor_params = {'publish_planning_scene': True, 'publish_geometry_updates': True, 'publish_state_updates': True,
                                    'publish_transforms_updates': True,}

    # currently using basic fr3 control, change yaml file to something else later
    moveit_yaml = load_yaml('fr3dualarm_workcell', 'config/fr3dual_moveitcontroller.yaml')
    moveit_controllers = {'moveit_simple_controller_manager': moveit_yaml,
                        'moveit_controller_manager': 'moveit_simple_controller_manager/MoveItSimpleControllerManager',}

    # one node will create two move groups for separate planning between arms (7x2 joints),
    # this should also work for single group spanning both robots (14 joints) since those groups are
    # defined separately in the semantic xacro and OMPL config
    # RViz will default to the dual_arm group, but it can be changed from the Motion Planning group drop down menu
    move_group_node = Node(
        package = 'moveit_ros_move_group',
        executable = 'move_group',
        namespace = namespace,
        output = 'screen',
        parameters = [fr3_desc, fr3_desc_semantic, kinematics_config, joint_limits_config,
                    ompl_planning_pipeline_config, trajectory, moveit_controllers, planning_scene_monitor_params,
                    {'use_sim_time': False}]
    )
    # use_sim_time may need to be set back to True

    nodes = [
        move_group_node,
        rviz_node,
    ]
    return nodes

def generate_launch_description():
    return LaunchDescription([
        OpaqueFunction(function=launch_setup)
    ])