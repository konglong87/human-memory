# Human Memory System (人类仿生记忆系统)

> 让 AI 像人类一样思考、记忆和总结经验

[English](#english-version) | [中文文档](#中文文档)

---

## 中文文档

### 📖 项目简介

Human Memory System 是一个基于人类认知的智能记忆系统，能够记录经验教训、预测风险、主动预警。系统模拟人类的短期记忆、情节记忆、长期记忆和世界知识，通过多维度重要性评估和记忆衰减机制，实现智能化的知识管理和风险预防。

### ✨ 核心特性

- ✅ **6层记忆架构** - 短期记忆、情节记忆、长期记忆、世界知识、经验教训、流水账
- ✅ **智能重要性评估** - 多维度评分 + 强化 + 衰减机制
- ✅ **图关系引擎** - 实体关系 + 知觉联合启动
- ✅ **预测预警系统** - 场景检测 + 教训匹配 + 智能建议
- ✅ **记忆衰减机制** - 模拟人类遗忘曲线
- ✅ **SQLite 嵌入式存储** - 无需外部数据库依赖

### 🎯 应用场景

- **AI Agent 记忆管理** - 让 AI Agent 拥有持久化的记忆和经验学习能力
- **风险评估系统** - 基于历史经验的智能预警
- **知识管理系统** - 个人或团队的知识积累与检索
- **决策辅助系统** - 通过历史教训辅助决策
- **安全提醒系统** - 场景识别与主动预警

### 🚀 快速开始

#### 安装

```bash
# 克隆仓库
git clone https://github.com/konglong87/human-memory.git
cd human-memory

# 安装依赖
pip install -r requirements.txt

# 安装项目
pip install -e .
```

#### 初始化数据库

```bash
python scripts/init_database.py
```

#### 基本使用

```python
from human_memory.engine.sqlite_storage import SQLiteStorage
from human_memory.engine.evaluator import ImportanceEvaluator
from human_memory.engine.warning_engine import WarningEngine

# 初始化系统
storage = SQLiteStorage()
evaluator = ImportanceEvaluator()
warning_engine = WarningEngine()

# 写入记忆
episode = {
    'timestamp': '2026-04-14',
    'location': '北京',
    'weather': '下雨',
    'event': '下雨天开车差点追尾',
    'content': '今天下雨开车去接孩子，路上差点追尾，幸好及时刹车',
    'importance': {
        'initial': -7.2,
        'current': -7.2,
        'nature': 'negative'
    }
}
episode_id = storage.save_episode(episode)
print(f"记忆已保存，ID: {episode_id}")

# 查询记忆
episodes = storage.query_episodes(limit=10)
for ep in episodes:
    print(f"{ep['timestamp']}: {ep['event']}")

# 生成预警
scenario = warning_engine.detect_scenario("下雨天开车")
warning = warning_engine.generate_warning(scenario, lessons)
print(warning)
```

#### 运行测试

```bash
python test_mvp.py
```

### 🔌 Claude Code 集成

本项目可作为 Claude Code 的 skill 使用，通过 Hooks 系统实现智能记忆管理。

#### 启用插件

在 `~/.claude/settings.json` 中添加：

```json
{
  "enabledPlugins": {
    "human-memory@human-memory": true
  },
  "extraKnownMarketplaces": {
    "human-memory": {
      "source": {
        "source": "local",
        "path": "/Users/konglong/GolandProjects/human-memory"
      }
    }
  }
}
```

重启 Claude Code 后生效。

#### 使用方式

**Session 启动时**：
- 系统自动注入轻量级提示，告知 skill 可用
- 显示触发关键词：记忆、教训、预警、经验等

**主动调用**：
```bash
# 写入记忆
/human-memory write 今天下雨开车差点追尾，幸好及时刹车

# 查询记忆
/human-memory query 开车

# 生成预警
/human-memory warning 下雨开车

# 查看统计
/human-memory stats
```

**触发关键词自动识别**：
当输入包含"记忆"、"教训"、"预警"等关键词时，可主动调用 skill 进行记录。

#### Hooks 配置

项目已配置 SessionStart hook，在 `hooks/hooks.json` 中定义：

```json
{
  "hooks": {
    "SessionStart": [
      {
        "matcher": "startup|resume|clear|compact",
        "hooks": [
          {
            "type": "command",
            "command": "\"${CLAUDE_PLUGIN_ROOT}/hooks/run-hook.cmd\" session-start",
            "async": false
          }
        ]
      }
    ]
  }
}
```

**设计原则**：
- ✅ 轻量级提示（~150 tokens），避免浪费
- ✅ SQLite 已持久化，无需 SessionEnd 备份
- ✅ 用户主动调用，避免过度自动化
- ✅ 系统简洁可靠，Hook 数量最少

详细 skill 文档见 [SKILL.md](SKILL.md)。

### 📚 核心算法

#### 重要性评估

```python
基础分 = intensity×0.3 + duration×0.3 + danger×0.3 + scarcity×0.1
重要性 = 基础分 × (positive ? +1 : -1)
```

#### 记忆强化

```python
new_importance = MIN(10, |old| + trigger_count×0.3 + log(trigger_count+1)×0.2)
```

#### 记忆衰减

```python
clarity = importance × e^(-λ×days_passed)
```

### 📖 记忆类型

| 类型 | 说明 | 示例 |
|------|------|------|
| 情节记忆 | 个人经历事件 | "2026-04-14 下雨开车差点追尾" |
| 经验教训 | 提取的规则 | "雨天路滑，减速慢行" |
| 世界知识 | 通用知识 | "下雨路滑的科学原理" |
| 短期记忆 | 临时信息 | 缓存最近查询 |
| 流水账 | 详细记录 | 每日活动记录 |

### 🗂 项目结构

```
human-memory/
├── .claude-plugin/     # Claude Code Plugin 配置
│   ├── plugin.json         # Plugin 定义（hooks 指向）
│   └── marketplace.json    # Marketplace 元数据
├── hooks/               # Claude Code Hooks 系统
│   ├── hooks.json          # Hook 配置（SessionStart）
│   ├── session-start       # Session 启动脚本
│   └── run-hook.cmd        # 跨平台 wrapper
├── engine/              # 核心引擎
│   ├── sqlite_storage.py    # SQLite存储层
│   ├── sqlite_graph.py      # 图引擎
│   ├── evaluator.py         # 重要性评估器
│   ├── extractor.py         # AI提取器
│   ├── warning_engine.py    # 预警引擎
│   └── storage.py           # 存储抽象接口
├── utils/               # 工具模块
│   └── config_loader.py     # 配置加载器
├── schemas/             # 数据模式定义
├── modules/             # 扩展模块
├── workflows/           # 工作流
├── exceptions.py        # 异常定义
├── test_mvp.py          # MVP测试
├── memory-data/         # 数据目录（运行时创建）
│   ├── memory.db            # SQLite数据库
│   ├── config.yaml          # 配置文件
│   └── world-knowledge/     # 知识库
├── SKILL.md             # Claude Skill 文档（完整功能说明）
├── README.md            # 本文件
├── LICENSE              # MIT许可证
├── requirements.txt     # 依赖列表
└── setup.py             # 安装配置
```

### ⚙️ 配置说明

创建 `memory-data/config.yaml`:

```yaml
memory_system:
  version: '1.3.0'
  database:
    path: 'memory-data/memory.db'

  importance:
    weights:
      intensity: 0.30    # 影响强度权重
      duration: 0.30     # 持续时间权重
      danger: 0.30       # 风险程度权重
      scarcity: 0.10     # 稀缺性权重
    decay_rate: 0.001    # 衰减速率
    clarity_threshold: 0.1
    reinforcement:
      trigger_increment: 0.3
      log_bonus: 0.2
      max_importance: 10.0

  warning:
    levels:
      P0: {threshold: 8.0, style: 'interrupt'}  # 生命危险
      P1: {threshold: 6.0, style: 'append'}     # 安全风险
      P2: {threshold: 3.0, style: 'embed'}      # 一般建议
      P3: {threshold: 0.0, style: 'query'}      # 参考信息

  retrieval:
    embedding:
      batch_size: 100
      retry_interval: 3600
      delay_between_calls: 0.5
    clustering:
      base_cluster_multiplier: 3
      base_retrieval_multiplier: 2
      min_cluster_size: 5
      adaptive_thresholds:
        low_memory: 50
        high_memory: 200
```

### 📊 性能指标

- **查询响应**: <100ms (1000条记录)
- **向量检索**: <200ms (embedding查询)
- **聚类抑制**: <300ms (去冗余检索)
- **重要性评估**: <10ms
- **内存占用**: <50MB
- **测试覆盖**: 87个测试100%通过

### 🔧 扩展开发

#### 添加行业知识

```yaml
# memory-data/world-knowledge/medical.yaml
category: medical
industry: "医疗/卫生"
knowledge:
  - id: wk-medical-001
    title: "药物配伍禁忌"
    content: "某些药物不能同时使用..."
    keywords: ["药物", "配伍", "禁忌"]
    importance: 9.5
```

#### 自定义评估权重

```yaml
# 调整权重以适应特定场景
importance:
  weights:
    intensity: 0.35  # 增加强度权重
    danger: 0.40     # 增加风险权重
```

### 🛣️ 路线图

**v1.3** (已完成):
- ✅ 牛顿冷却遗忘算法（Week 1-2）
- ✅ 自动筛选机制（Week 3-4）
- ✅ 用进废退强化机制（Week 5-6）
- ✅ 多租户安全隔离（Week 7-8）
- ✅ Embedding生成与向量检索（Week 9-10）
- ✅ 聚类抑制检索引擎（Week 9-10）
- ✅ 系统集成与最终验证（Week 11-12）

**v1.4** (计划中):
- 完整AI提取集成（Claude API）
- 云端同步
- Web界面

**v2.0** (未来):
- 多模态记忆（图片、音频）
- 协作记忆功能
- REST API服务
- 高级可视化分析

### 🤝 贡献指南

欢迎贡献代码、报告问题或提出建议！

1. Fork 本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 开启 Pull Request

### 📝 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

### 👥 作者

- **恐龙创新部** - 初始工作

### 🙏 致谢

感谢所有为这个项目做出贡献的开发者。

---

## English Version

### 📖 Overview

Human Memory System is an intelligent memory system based on human cognition that can record experiences and lessons, predict risks, and provide proactive warnings. The system simulates human short-term memory, episodic memory, long-term memory, and world knowledge through multi-dimensional importance evaluation and memory decay mechanisms to achieve intelligent knowledge management and risk prevention.

### ✨ Key Features

- ✅ **6-Layer Memory Architecture** - Short-term, episodic, long-term, world knowledge, lessons learned, activity log
- ✅ **Intelligent Importance Evaluation** - Multi-dimensional scoring + reinforcement + decay
- ✅ **Graph Relationship Engine** - Entity relationships + associative activation
- ✅ **Predictive Warning System** - Scenario detection + lesson matching + intelligent suggestions
- ✅ **Memory Decay Mechanism** - Simulates human forgetting curve
- ✅ **SQLite Embedded Storage** - No external database dependencies

### 🚀 Quick Start

#### Installation

```bash
git clone https://github.com/konglong87/human-memory.git
cd human-memory
pip install -r requirements.txt
pip install -e .
```

#### Initialize Database

```bash
python scripts/init_database.py
```

#### Claude Code Integration

This project can be used as a Claude Code skill with intelligent memory management through the Hooks system.

**Enable Plugin**:

Add to `~/.claude/settings.json`:

```json
{
  "enabledPlugins": {
    "human-memory@human-memory": true
  },
  "extraKnownMarketplaces": {
    "human-memory": {
      "source": {
        "source": "local",
        "path": "/path/to/human-memory"
      }
    }
  }
}
```

Restart Claude Code to activate.

**Usage**:

```bash
# Write memory
/human-memory write Near collision while driving in rain

# Query memory
/human-memory query driving

# Generate warning
/human-memory warning rain driving

# View statistics
/human-memory stats
```

**Session Startup**:
- Lightweight notification injected (~150 tokens)
- Trigger keywords: memory, lesson, warning, experience

See [SKILL.md](SKILL.md) for detailed skill documentation.

#### Basic Usage

```python
from human_memory.engine.sqlite_storage import SQLiteStorage
from human_memory.engine.evaluator import ImportanceEvaluator

storage = SQLiteStorage()
evaluator = ImportanceEvaluator()

# Save memory
episode = {
    'timestamp': '2026-04-14',
    'event': 'Near collision while driving in rain',
    'importance': {'initial': -7.2, 'current': -7.2}
}
episode_id = storage.save_episode(episode)

# Query memories
episodes = storage.query_episodes(limit=10)
```

### 📚 Memory Types

| Type | Description | Example |
|------|-------------|---------|
| Episodic Memory | Personal events | "2026-04-14 Near collision in rain" |
| Lessons Learned | Extracted rules | "Slow down when driving in rain" |
| World Knowledge | General knowledge | "Physics of wet roads" |
| Short-term Memory | Temporary info | Recent queries cache |
| Activity Log | Detailed records | Daily activity records |

### 🗂 Project Structure

```
human-memory/
├── .claude-plugin/     # Claude Code Plugin config
│   ├── plugin.json         # Plugin definition
│   └── marketplace.json    # Marketplace metadata
├── hooks/               # Claude Code Hooks system
│   ├── hooks.json          # Hook configuration
│   ├── session-start       # Session startup script
│   └── run-hook.cmd        # Cross-platform wrapper
├── engine/              # Core engines
├── utils/               # Utility modules
├── schemas/             # Data schemas
├── modules/             # Extension modules
├── workflows/           # Workflows
├── test_mvp.py          # MVP tests
├── memory-data/         # Data directory (runtime)
└── SKILL.md             # Claude Skill documentation
```

### 📊 Performance

- Query response: <100ms (1000 records)
- Graph traversal: <500ms (3-layer depth)
- Importance evaluation: <10ms
- Memory footprint: <50MB

### 🛣️ Roadmap

**v1.1** (Planned):
- Full AI extraction integration
- Multi-user support
- Cloud sync
- Web interface

**v2.0** (Future):
- Vector semantic search
- Multi-modal memory (images, audio)
- Collaborative memory
- REST API service

### 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

**立即开始**: 运行 `python test_mvp.py` 查看完整演示！

**Get Started**: Run `python test_mvp.py` to see a full demo!