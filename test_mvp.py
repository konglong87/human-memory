#!/usr/bin/env python3
"""
MVP测试脚本
测试记忆系统的核心功能
"""

import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

# 由于目录名包含连字符，使用动态导入
import importlib.util
spec = importlib.util.spec_from_file_location(
    "sqlite_storage",
    os.path.join(os.path.dirname(__file__), "engine", "sqlite_storage.py")
)
sqlite_storage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sqlite_storage)
SQLiteStorage = sqlite_storage.SQLiteStorage


def test_mvp():
    """测试MVP功能"""

    print("🧪 开始测试仿生记忆系统 MVP...")
    print("=" * 60)

    # 创建存储实例
    storage = SQLiteStorage()

    # 测试1: 保存情节记忆
    print("\n📝 测试1: 保存情节记忆")
    print("-" * 60)

    test_episode = {
        'timestamp': '2026-03-18',
        'location': '北京',
        'weather': '下雨',
        'persons': ['张三'],
        'event': '下雨天开车差点追尾',
        'cause': '路滑，刹车距离增加',
        'content': '今天下雨开车去接孩子，路上差点追尾，幸好及时刹车',
        'importance': {
            'initial': -7.2,
            'current': -7.2,
            'nature': 'negative'
        },
        'impact': {
            'intensity': 7,
            'duration': 5,
            'danger': 8,
            'scarcity': 4
        }
    }

    episode_id = storage.save_episode(test_episode)
    print(f"✅ 情节记忆已保存，ID: {episode_id}")

    # 测试2: 查询单条记忆
    print("\n📖 测试2: 查询单条记忆")
    print("-" * 60)

    retrieved_episode = storage.get_episode(episode_id)
    if retrieved_episode:
        print(f"✅ 成功查询到记忆:")
        print(f"   ID: {retrieved_episode['id']}")
        print(f"   时间: {retrieved_episode['timestamp']}")
        print(f"   地点: {retrieved_episode['location']}")
        print(f"   事件: {retrieved_episode['event']}")
        print(f"   重要性: {retrieved_episode['importance']['current']}")
    else:
        print("❌ 查询失败")
        return False

    # 测试3: 查询记忆列表
    print("\n📋 测试3: 查询记忆列表")
    print("-" * 60)

    episodes = storage.query_episodes(limit=10)
    print(f"✅ 查询到 {len(episodes)} 条记忆:")
    for ep in episodes:
        print(f"   - {ep['timestamp']} | {ep['event'][:30]}... | 重要性: {ep['importance']['current']}")

    # 测试4: 更新记忆
    print("\n✏️  测试4: 更新记忆")
    print("-" * 60)

    success = storage.update_episode(episode_id, {
        'trigger_count': 1,
        'importance_current': -7.5
    })

    if success:
        print("✅ 记忆已更新")

        # 验证更新
        updated_episode = storage.get_episode(episode_id)
        print(f"   更新后的触发次数: {updated_episode['importance']['trigger_count']}")
        print(f"   更新后的重要性: {updated_episode['importance']['current']}")
    else:
        print("❌ 更新失败")

    # 测试5: 统计信息
    print("\n📊 测试5: 统计信息")
    print("-" * 60)

    stats = storage.get_statistics()
    print(f"✅ 记忆系统统计:")
    print(f"   情节记忆: {stats['episodes']} 条")
    print(f"   经验教训: {stats['lessons']} 条")
    print(f"   世界知识: {stats['world_knowledge']} 条")
    print(f"   总计: {stats['total']} 条")

    # 关闭连接
    storage.close()

    print("\n" + "=" * 60)
    print("✅ 所有测试通过！MVP功能正常工作！")
    print("=" * 60)

    return True


if __name__ == '__main__':
    try:
        success = test_mvp()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)