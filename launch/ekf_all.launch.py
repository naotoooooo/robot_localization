# Copyright 2018 Open Source Robotics Foundation, Inc.
# Copyright 2019 Samsung Research America
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from launch import LaunchDescription
from ament_index_python.packages import get_package_share_directory
import launch_ros.actions
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.actions import IncludeLaunchDescription
import os

def generate_launch_description():
    # robot_localization (元の設定を維持)
    ekf_node = launch_ros.actions.Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node',
        output='screen',
        parameters=[
            '/home/user/ws/src/robot_localization/params/ekf_test1.yaml',
            {'use_sim_time': False},
        ],
    )

    # Xsens MTi ドライバの既存 launch を取り込み
    xsens_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('xsens_mti_ros2_driver'),
                'launch',
                'xsens_mti_node.launch.py'
            )
        )
    )

    # base_link -> imu_link の静的 TF
    static_tf = launch_ros.actions.Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_base_to_imu',
        arguments=[
            '0', '0', '0',       # x y z
            '0', '3.1416', '0',  # roll pitch yaw
            'base_link', 'imu_link'
        ],
    )

    # WHILL オドメトリ（基本設定はノード側デフォルトを使用）
    whill_odom = launch_ros.actions.Node(
        package='whill_odom_from_state',
        executable='whill_odom_from_state',
        name='whill_odom_from_state',
        output='screen'
        # 必要ならここに parameters=[{'wheel_radius': 0.1325, ...}] を追加
    )

    return LaunchDescription([
        ekf_node,
        xsens_launch,
        static_tf,
        whill_odom,
    ])
