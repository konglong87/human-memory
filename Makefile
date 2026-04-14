# Makefile for Human Memory System

.PHONY: help install test init clean run docs

# 默认目标
help:
	@echo "Human Memory System - Makefile Commands"
	@echo "========================================="
	@echo "make install     - 安装依赖和项目"
	@echo "make init        - 初始化数据库和配置"
	@echo "make test        - 运行MVP测试"
	@echo "make clean       - 清理临时文件和数据库"
	@echo "make run         - 运行示例程序"
	@echo "make docs        - 查看文档"
	@echo ""

# 安装
install:
	@echo "📦 安装依赖..."
	pip install -r requirements.txt
	@echo "📦 安装项目..."
	pip install -e .
	@echo "✅ 安装完成!"

# 初始化
init:
	@echo "🚀 初始化数据库和配置..."
	python scripts/init_database.py
	@if [ ! -f "memory-data/config.yaml" ]; then \
		cp memory-data/config.yaml.example memory-data/config.yaml; \
		echo "✅ 配置文件已创建"; \
	fi
	@echo "✅ 初始化完成!"

# 测试
test:
	@echo "🧪 运行MVP测试..."
	python test_mvp.py
	@echo "✅ 测试完成!"

# 清理
clean:
	@echo "🧹 清理临时文件..."
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type f -name "*.db-journal" -delete 2>/dev/null || true
	@echo "✅ 清理完成!"
	@echo ""
	@echo "是否删除数据库？(y/N)"
	@read answer; \
	if [ "$$answer" = "y" ] || [ "$$answer" = "Y" ]; then \
		rm -f memory-data/memory.db; \
		echo "✅ 数据库已删除"; \
	fi

# 运行示例
run:
	@echo "🚀 运行示例程序..."
	python examples/basic_usage.py || echo "示例文件不存在，请先创建"

# 查看文档
docs:
	@echo "📚 打开README文档..."
	@if command -v open >/dev/null 2>&1; then \
		open README.md; \
	elif command -v xdg-open >/dev/null 2>&1; then \
		xdg-open README.md; \
	else \
		cat README.md; \
	fi