# Franka-FR3-dual-arm-workcell
Dual arm workcell for the Franka FR3

**WSL2, Ubuntu-24.04 (Noble), ROS2 Jazzy**

**_WORK IN PROGRESS_**


Installation:
```bash
git clone https://github.com/Polkky/Franka-FR3-dual-arm-workcell.git
```

```bash
cd Franka-FR3-dual-arm-workcell
```

```bash
docker compose build
```

```bash
docker compose up
```

In another terminal
```bash
sudo docker exec -it FRDualArm bash
```

Installing franka_ros2 (https://github.com/frankarobotics/franka_ros2/blob/jazzy/README.md)
```bash
git clone --branch jazzy https://github.com/frankarobotics/franka_ros2.git src/franka_ros2
```

```bash
vcs import src/franka_ros2 < src/franka_ros2/dependency.repos --recursive --skip-existing
```

```bash
sudo apt-get update
```

```bash
rosdep update
```

```bash
rosdep install --from-paths src --ignore-src --rosdistro jazzy -y --skip-keys=zed_wrapper
```

```bash
colcon build --symlink-install
```

```bash
source install/setup.bash
```

To test that franka_ros2 works:
```bash
ros2 launch franka_fr3_moveit_config moveit.launch.py robot_ip:=dont-care use_fake_hardware:=true
```

To run the simulation moveit launch file:
```bash
ros2 launch fr3dualarm_workcell fr3dual_moveit_gazebo.launch.py
```

To run the real workcell bringup:
```bash
ros2 launch fr3dualarm_workcell bringup_real_fr3dual.launch.py robot_ip:=... arm_prefix:=... namespace:=...
```
Run these on both PCs with their own corresponding robot_ip, namespace (e.g. 'left' and 'right') and arm_prefix ('left' and 'right') launch arguments.

To run the real moveit launch file:
```bash
ros2 launch fr3dualarm_workcell real_fr3dual_moveit.launch.py
```

To move the robot(s) to the home position open a second terminal and run:
```bash
ros2 run fr3dualarm_move_test move_home
```
This defaults to moving both arms. Add 'left' or 'right' at the end to move only one arm.


Test motion planning by checking the 'Motion planning' box and moving the robot goal state.
Then click 'Plan' in the bottom left panel to plan the motion, and 'Execute' to accomplish the motion.
The robot should move in both RViz and Gazebo. Planning a second time will fail due to control issues on the last joint.

