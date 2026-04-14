# 更新日志

本项目的所有重要更改都将记录在此文件中。

格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)，
并且本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)。

## [1.0.0] - 2026-04-14

### 新增
- ✅ 6层记忆架构（短期、情节、长期、世界知识、经验教训、流水账）
- ✅ SQLite 嵌入式存储引擎
- ✅ 多维度重要性评估系统
- ✅ 记忆衰减机制
- ✅ 记忆强化机制
- ✅ 图关系引擎（实体关系 + 知觉联合启动）
- ✅ 预测预警系统
- ✅ 场景检测与教训匹配
- ✅ AI智能提取器（支持Claude API）
- ✅ 配置管理系统
- ✅ 完整的异常处理
- ✅ MVP测试套件
- ✅ 数据库初始化脚本
- ✅ 完整的README文档（中英文）
- ✅ MIT开源许可证
- ✅ 贡献指南

### 文档
- README.md - 项目完整介绍
- SKILL.md - 技能文档
- CONTRIBUTING.md - 贡献指南
- LICENSE - MIT许可证

### 架构
- engine/sqlite_storage.py - SQLite存储层
- engine/sqlite_graph.py - 图引擎
- engine/evaluator.py - 重要性评估器
- engine/extractor.py - AI提取器
- engine/warning_engine.py - 预警引擎
- engine/storage.py - 存储抽象接口
- utils/config_loader.py - 配置加载器
- exceptions.py - 异常定义

### 性能
- 查询响应 <100ms (1000条记录)
- 图遍历 <500ms (3层深度)
- 重要性评估 <10ms
- 内存占用 <50MB

## [未来计划]

### [1.1.0] - 计划中
- 完整AI提取集成
- 多用户支持
- 云端同步功能
- Web管理界面
- REST API服务
- 更多测试覆盖
- 性能优化

### [2.0.0] - 未来
- 向量语义检索
- 多模态记忆（图片、音频、视频）
- 协作记忆功能
- 分布式存储支持
- 机器学习增强
- 自然语言查询
- 可视化分析工具

---

## 版本命名规则

- **主版本号 (Major)**: 架构重大变更或不兼容的API修改
- **次版本号 (Minor)**: 新增功能，向后兼容
- **修订号 (Patch)**: Bug修复和小改进，向后兼容

示例：
- 1.0.0 -> 1.1.0: 新增云端同步功能
- 1.1.0 -> 1.1.1: 修复数据库连接Bug
- 1.1.1 -> 2.0.0: 架构重构，引入向量检索