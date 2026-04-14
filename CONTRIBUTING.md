# 贡献指南

感谢你对 Human Memory System (人类仿生记忆系统) 的关注！我们欢迎任何形式的贡献。

## 如何贡献

### 报告问题

如果你发现了问题或有改进建议，请：

1. 在 [Issues](https://github.com/konglong87/human-memory/issues) 页面搜索是否已有相关问题
2. 如果没有，创建新的 Issue，详细描述：
   - 问题的描述
   - 复现步骤
   - 期望行为
   - 实际行为
   - 系统环境信息

### 提交代码

1. **Fork 仓库**
   ```bash
   git clone https://github.com/konglong87/human-memory.git
   ```

2. **创建特性分支**
   ```bash
   git checkout -b feature/amazing-feature
   ```

3. **编写代码**
   - 确保代码风格一致
   - 添加必要的测试
   - 更新相关文档

4. **运行测试**
   ```bash
   python test_mvp.py
   ```

5. **提交更改**
   ```bash
   git commit -m 'Add some amazing feature'
   ```

6. **推送到分支**
   ```bash
   git push origin feature/amazing-feature
   ```

7. **创建 Pull Request**
   - 详细描述你的更改
   - 关联相关 Issue

## 开发规范

### 代码风格

- 使用 Python 3.8+ 特性
- 遵循 PEP 8 编码规范
- 保持函数和类的文档完整
- 使用有意义的变量名

### 测试规范

- 为新功能添加测试
- 确保所有测试通过
- 测试覆盖率 > 80%

### 文档规范

- 更新 README.md
- 添加必要的注释
- 保持文档简洁清晰

## 项目结构

```
human-memory/
├── engine/          # 核心引擎（谨慎修改）
├── utils/           # 工具模块
├── scripts/         # 脚本工具
├── test_mvp.py      # MVP测试
└── memory-data/     # 数据目录（不提交）
```

## 许可证

通过贡献代码，你同意你的代码将按照 MIT 许可证授权。

## 联系方式

如有疑问，可以：
- 创建 Issue
- 发送邮件至 2235998553@qq.com

再次感谢你的贡献！