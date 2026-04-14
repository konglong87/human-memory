#!/usr/bin/env python3
"""
基本使用示例
演示 Human Memory System 的核心功能
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from engine.sqlite_storage import SQLiteStorage
from engine.evaluator import ImportanceEvaluator
from engine.warning_engine import WarningEngine


def main():
    """基本使用示例"""
    print("🧠 Human Memory System - 基本使用示例")
    print("=" * 60)

    # 初始化系统
    print("\n📦 初始化系统...")
    storage = SQLiteStorage()
    evaluator = ImportanceEvaluator()
    warning_engine = WarningEngine()
    print("✅ 系统初始化完成")

    # 示例1: 写入情节记忆
    print("\n" + "=" * 60)
    print("📝 示例1: 写入情节记忆")
    print("-" * 60)

    episode_data = {
        'timestamp': '2026-04-14',
        'location': '北京',
        'weather': '下雨',
        'event': '下雨天开车差点追尾',
        'cause': '路滑，刹车距离增加',
        'content': '今天下雨开车去接孩子，路上差点追尾，幸好及时刹车',
        'impact': {
            'intensity': 7,    # 影响强度 (1-10)
            'duration': 5,     # 持续时间 (分钟)
            'danger': 8,       # 风险程度 (1-10)
            'scarcity': 4      # 稀缺性 (1-10)
        }
    }

    # 评估重要性
    importance = evaluator.evaluate_importance(episode_data)
    episode_data['importance'] = importance

    # 保存记忆
    episode_id = storage.save_episode(episode_data)
    print(f"✅ 记忆已保存，ID: {episode_id}")
    print(f"   重要性评分: {importance['current']}")

    # 示例2: 查询记忆
    print("\n" + "=" * 60)
    print("📖 示例2: 查询记忆")
    print("-" * 60)

    # 查询所有记忆
    episodes = storage.query_episodes(limit=10)
    print(f"查询到 {len(episodes)} 条记忆:")
    for ep in episodes:
        print(f"   - {ep['timestamp']} | {ep['event']} | 重要性: {ep['importance']['current']}")

    # 示例3: 更新记忆（强化）
    print("\n" + "=" * 60)
    print("✏️  示例3: 更新记忆（强化）")
    print("-" * 60)

    # 模拟多次触发（强化记忆）
    storage.update_episode(episode_id, {
        'trigger_count': 3,
        'importance_current': -8.0  # 强化后的重要性
    })

    updated_ep = storage.get_episode(episode_id)
    print(f"✅ 记忆已强化")
    print(f"   触发次数: {updated_ep['importance']['trigger_count']}")
    print(f"   当前重要性: {updated_ep['importance']['current']}")

    # 示例4: 记忆衰减
    print("\n" + "=" * 60)
    print("⏰ 示例4: 记忆衰减")
    print("-" * 60)

    days_passed = 30
    clarity = evaluator.calculate_clarity(importance['current'], days_passed)
    print(f"经过 {days_passed} 天后的清晰度: {clarity:.3f}")
    print(f"原重要性: {importance['current']}")
    print(f"衰减公式: clarity = importance × e^(-λ×days)")

    # 示例5: 统计信息
    print("\n" + "=" * 60)
    print("📊 示例5: 统计信息")
    print("-" * 60)

    stats = storage.get_statistics()
    print(f"记忆系统统计:")
    print(f"   情节记忆: {stats['episodes']} 条")
    print(f"   经验教训: {stats['lessons']} 条")
    print(f"   世界知识: {stats['world_knowledge']} 条")
    print(f"   总计: {stats['total']} 条")

    # 示例6: 预警系统
    print("\n" + "=" * 60)
    print("⚠️  示例6: 预警系统")
    print("-" * 60)

    # 场景检测
    scenario = warning_engine.detect_scenario("下雨天开车")
    print(f"检测到的场景:")
    print(f"   实体: {scenario['entities']}")
    print(f"   风险级别: {scenario['risk_level']}")
    print(f"   关键词: {scenario['keywords']}")

    # 关闭连接
    storage.close()

    print("\n" + "=" * 60)
    print("✅ 示例演示完成!")
    print("=" * 60)
    print("\n下一步:")
    print("1. 查看 README.md 了解更多功能")
    print("2. 查看 engine/ 目录了解实现细节")
    print("3. 尝试创建自己的记忆和应用场景")


if __name__ == '__main__':
    try:
        main()
    except Exception as e:
        print(f"\n❌ 运行失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)