"""Setup script for greeting_voice_bringup."""
from setuptools import setup

package_name = 'greeting_voice_bringup'

setup(
    name=package_name,
    version='0.1.0',
    packages=[],
    data_files=[
        ('share/ament_index/resource_index/packages',
         ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/config', ['config/bringup.yaml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='King Dream',
    maintainer_email='293778227+kingdream-cn@users.noreply.github.com',
    description='语音交互模式一键启停（预检/开/关/巡检）',
    license='Apache-2.0',
    scripts=['scripts/voice_interaction_ctl.sh'],
)
