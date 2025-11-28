# dual_ekf_navsat_all.launch.py

# Copyright 2018 Open Source Robotics Foundation, Inc.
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
import launch_ros.actions
import launch.actions
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource

import os
from ament_index_python.packages import get_package_share_directory


def generate_launch_description():
    # --- robot_localization のパラメータファイル ---
    robot_localization_dir = get_package_share_directory('robot_localization')
    parameters_file_dir = os.path.join(robot_localization_dir, 'params')
    parameters_file_path = os.path.join(
        parameters_file_dir,
        'dual_ekf_navsat_example_test.yaml'
    )

    os.environ['FILE_PATH'] = str(parameters_file_dir)

    # --- Xsens MTi ドライバの既存 launch を取り込み ---
    xsens_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('xsens_mti_ros2_driver'),
                'launch',
                'xsens_mti_node.launch.py'
            )
        )
    )

    # --- NTRIP クライアントの launch を取り込み ---
    ntrip_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('ntrip_client'),
                'launch',
                'ntrip_client_launch.py'
            )
        )
    )

    # --- u-blox GPS ノードの launch を取り込み ---
    ublox_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(
                get_package_share_directory('ublox_gps'),
                'launch',
                'ublox_gps_node-launch.py'
            )
        )
    )

    # --- base_link -> imu_link の静的 TF ---
    # arguments: x y z qx qy qz qw  parent  child
    static_tf_imu = launch_ros.actions.Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_base_to_imu',
        arguments=[
            '0', '0', '0',          # x y z
            '0.7071', '0.7071', '0', '0',  # qx qy qz qw（IMU の向きに合わせて要調整）
            'base_link', 'imu_link'
        ],
    )

    # --- base_link -> gps の静的 TF（左に 0.13 m） ---
    static_tf_gps = launch_ros.actions.Node(
        package='tf2_ros',
        executable='static_transform_publisher',
        name='static_tf_base_to_gps',
        arguments=[
            '0', '0.13', '0',   # x y z（左に 13 cm）
            '0', '0', '0', '1', # 単位クォータニオン
            'base_link', 'gps'
        ],
    )

    # --- WHILL オドメトリ ノード ---
    whill_odom = launch_ros.actions.Node(
        package='whill_odom_from_state',
        executable='whill_odom_from_state',
        name='whill_odom_from_state',
        output='screen',
        # parameters=[{'wheel_radius': 0.1325, ...}]  # 必要ならここに追加
    )

    # --- 既存の EKF / navsat_transform ---
    ekf_local = launch_ros.actions.Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node_odom',
        output='screen',
        parameters=[parameters_file_path],
        remappings=[('odometry/filtered', 'odometry/local')]
    )

    ekf_global = launch_ros.actions.Node(
        package='robot_localization',
        executable='ekf_node',
        name='ekf_filter_node_map',
        output='screen',
        parameters=[parameters_file_path],
        remappings=[('odometry/filtered', 'odometry/global')]
    )

    navsat = launch_ros.actions.Node(
        package='robot_localization',
        executable='navsat_transform_node',
        name='navsat_transform',
        output='screen',
        parameters=[parameters_file_path],
        remappings=[
            ('gps/fix', 'ublox_gps_node/fix'),
            ('odometry/filtered', 'odometry/global'),
            ('imu', 'imu/data'),
        ]
    )

    return LaunchDescription([
        DeclareLaunchArgument(
            'output_final_position',
            default_value='false'
        ),
        DeclareLaunchArgument(
            'output_location',
            default_value='~/dual_ekf_navsat_example_debug.txt'
        ),

        # 追加センサ系
        xsens_launch,
        ntrip_launch,
        ublox_launch,
        static_tf_imu,
        static_tf_gps,
        whill_odom,

        # robot_localization 系
        ekf_local,
        ekf_global,
        navsat,
    ])
