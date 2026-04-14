"""
配置加载器
负责加载和管理系统配置
"""

import yaml
import os
from typing import Dict, Any, Optional


class ConfigLoader:
    """配置加载器"""

    _instance = None
    _config = None

    def __new__(cls, config_path: str = None):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, config_path: str = None):
        """
        初始化配置加载器

        Args:
            config_path: 配置文件路径，默认为 memory-data/config.yaml
        """
        if self._config is None:
            if config_path is None:
                # 查找项目根目录
                current_dir = os.path.dirname(os.path.abspath(__file__))
                project_root = os.path.dirname(os.path.dirname(current_dir))  # utils -> human-memory (两层)
                config_path = os.path.join(project_root, 'memory-data', 'config.yaml')

            self.config_path = config_path
            self._config = self._load_config()

    def _load_config(self) -> Dict:
        """加载配置文件"""
        if not os.path.exists(self.config_path):
            print(f"⚠️  配置文件不存在: {self.config_path}")
            print(f"使用默认配置")
            return self._default_config()

        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                print(f"✅ 配置文件加载成功: {self.config_path}")
                return config
        except Exception as e:
            print(f"❌ 配置文件加载失败: {e}")
            print(f"使用默认配置")
            return self._default_config()

    def _default_config(self) -> Dict:
        """默认配置"""
        return {
            'memory_system': {
                'version': '1.0.0',
                'database': {
                    'path': 'memory-data/memory.db'
                },
                'importance': {
                    'weights': {
                        'intensity': 0.30,
                        'duration': 0.30,
                        'danger': 0.30,
                        'scarcity': 0.10
                    },
                    'decay_rate': 0.001,
                    'clarity_threshold': 0.1,
                    'reinforcement': {
                        'trigger_increment': 0.3,
                        'log_bonus': 0.2,
                        'max_importance': 10.0
                    }
                },
                'warning': {
                    'levels': {
                        'P0': {'threshold': 8.0, 'style': 'interrupt'},
                        'P1': {'threshold': 6.0, 'style': 'append'},
                        'P2': {'threshold': 3.0, 'style': 'embed'},
                        'P3': {'threshold': 0.0, 'style': 'query'}
                    }
                }
            }
        }

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置值

        Args:
            key_path: 配置路径，如 'importance.weights.intensity'
            default: 默认值

        Returns:
            配置值，如果不存在则返回默认值

        Example:
            >>> config = ConfigLoader()
            >>> weights = config.get('memory_system.importance.weights')
            >>> intensity_weight = config.get('memory_system.importance.weights.intensity', 0.3)
        """
        keys = key_path.split('.')
        value = self._config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def get_all(self) -> Dict:
        """获取所有配置"""
        return self._config.copy()

    def reload(self):
        """重新加载配置"""
        self._config = self._load_config()
        print(f"✅ 配置已重新加载")


# 全局配置实例
_config_instance = None


def get_config(config_path: str = None) -> ConfigLoader:
    """
    获取全局配置实例

    Args:
        config_path: 配置文件路径（仅第一次调用时有效）

    Returns:
        ConfigLoader实例
    """
    global _config_instance
    if _config_instance is None:
        _config_instance = ConfigLoader(config_path)
    return _config_instance