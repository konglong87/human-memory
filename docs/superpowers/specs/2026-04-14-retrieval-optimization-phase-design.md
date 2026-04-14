# Week 9-12 检索优化阶段设计文档

**项目**: human-memory 人类记忆系统  
**阶段**: Week 9-12 检索优化（聚类抑制机制）  
**日期**: 2026-04-14  
**版本**: v1.0  
**状态**: 设计完成，待用户审查

---

## 1. 项目背景

### 1.1 已完成阶段（Week 1-8）

前四个阶段已验证核心哲学链：

```
遗忘 → 篮选 → 适者生存 → 用进废退 → 用户隔离
```

**成果统计**：
- ✅ 47个测试100%通过
- ✅ Schema v1.2.0（多租户隔离）
- ✅ NewtonCoolingEngine（牛顿冷却遗忘）
- ✅ MemoryCleanupEngine（自动清理筛选）
- ✅ MemoryAccessTracker（用进废退强化）
- ✅ 多租户安全隔离（user_id权限验证）

### 1.2 Week 9-12 目标

**核心哲学**：检索质量优化（去冗余、提质量）

**技术手段**：
- 向量检索（相似度匹配）
- 聚类抑制（KMeans去冗余）
- 双重排序（相似度 + 频次）
- 自适应参数（动态调整检索策略）

**预期成果**：
- 提升检索质量（减少重复相似记忆）
- 融合用进废退机制（高频记忆权重提升）
- 保持零额外依赖架构风格

---

## 2. 核心设计决策

### 2.1 架构方案：SQLite + NumPy（零额外依赖）

**决策理由**：
- ❌ 不引入ChromaDB（避免双存储复杂性）
- ✅ SQLite BLOB字段存储embedding向量
- ✅ NumPy计算cosine相似度（性能足够）
- ✅ scikit-learn KMeans聚类（唯一新依赖）

**性能评估**：
- 当前数据规模：47条测试记忆
- NumPy方案适用范围：< 10000条记忆
- 检索延迟预期：< 100ms（满足测试需求）

**架构对比**：

| 方案 | ChromaDB | NumPy方案（选择） |
|------|----------|------------------|
| 新依赖 | chromadb | ✅ 无 |
| 架构复杂度 | 双存储 | ✅ 单存储 |
| 性能 | 超高（HNSW） | ✅ 足够（万级） |
| 开源友好 | 需安装依赖 | ✅ 一键可用 |

### 2.2 Embedding生成策略：AI工具生成（无独立模型）

**决策理由**：
- ❌ 不引入all-MiniLM-L6-v2独立embedding模型
- ✅ 利用现有AI工具（Claude Code/OpenCode等）
- ✅ 统一AI调用流程（内容提取 + embedding生成）
- ✅ 避免额外依赖和API密钥配置

**生成时机**：混合策略（方案D）

- 新记忆：保存时立即生成（实时可用）
- 历史记忆：启动时批量补齐（Week 1-8的47条）
- 失败fallback：后台定时任务补齐（不阻塞主流程）

**可靠性保障**：

```
保存流程：
├─ 尝试生成embedding
│  ├─ 成功 → 存入SQLite（embedding字段）
│  └─ 失败 → 存NULL（后台补齐）
│
检索流程：
├─ 查询记忆
│  ├─ 有embedding → 聚类抑制检索
│  └─ 无embedding → 传统SQL检索（fallback）
```

### 2.3 参数策略：可配置 + 自适应

**配置参数**（memory-data/config.yaml）：

```yaml
retrieval:
  clustering:
    base_cluster_multiplier: 3      # 基础聚类倍数
    base_retrieval_multiplier: 2    # 基础检索倍数
    min_cluster_size: 5             # 最小聚类簇数
    adaptive_thresholds:            # 自适应阈值
      low_memory: 50                # 低记忆数量阈值
      high_memory: 200              # 高记忆数量阈值
```

**自适应逻辑**：

- 记忆 < 50条：降低倍数（避免过度聚类）
- 记忆 50-200条：使用基础参数
- 记忆 > 200条：提高倍数（确保多样性）

**动态调整公式**：

```python
if embedded_count < 50:
    cluster_multiplier = base_cluster * 0.5
elif embedded_count > 200:
    cluster_multiplier = base_cluster * 1.5
else:
    cluster_multiplier = base_cluster
```

---

## 3. 数据结构设计

### 3.1 SQLite Schema迁移（v1.3.0）

**迁移文件**：`schemas/migration_003_retrieval_optimization.sql`

```sql
-- 版本：v1.3.0
-- 目标：检索优化支持（向量存储+聚类抑制）

-- 1. episodes表添加embedding字段
ALTER TABLE episodes ADD COLUMN embedding BLOB;
-- 存储：AI生成的embedding向量（float32数组）

-- 2. lessons表添加embedding字段
ALTER TABLE lessons ADD COLUMN embedding BLOB;

-- 3. world_knowledge表添加embedding字段
ALTER TABLE world_knowledge ADD COLUMN embedding BLOB;

-- 4. 添加索引加速embedding状态查询
CREATE INDEX idx_episodes_embedding_status 
ON episodes(embedding IS NULL);

CREATE INDEX idx_lessons_embedding_status 
ON lessons(embedding IS NULL);

CREATE INDEX idx_world_knowledge_embedding_status 
ON world_knowledge(embedding IS NULL);
```

**设计要点**：
- ✅ embedding字段允许NULL（历史记忆或生成失败）
- ✅ 表达式索引加速"缺失embedding"查询
- ✅ 统一字段名（所有记忆类型一致）

### 3.2 Embedding存储规范

**向量维度**：由AI工具决定（例如1024维）
**存储格式**：NumPy float32数组 → BLOB字节流

**编码示例**：

```python
# 存入SQLite
embedding_array = np.array(embedding_list, dtype=np.float32)
embedding_bytes = embedding_array.tobytes()

cursor.execute("""
    UPDATE episodes SET embedding = ? WHERE id = ?
""", [embedding_bytes, memory_id])

# 从SQLite读取
cursor.execute("SELECT embedding FROM episodes WHERE id = ?", [memory_id])
embedding_bytes = cursor.fetchone()[0]
embedding_array = np.frombuffer(embedding_bytes, dtype=np.float32)
```

### 3.3 配置文件扩展

**文件**：`memory-data/config.yaml`

```yaml
# Week 1-8 配置（已存在）
memory_system:
  importance:
    weights:
      intensity: 0.30
      duration: 0.30
      danger: 0.30
      scarcity: 0.10

# Week 9-12 新增配置
retrieval:
  clustering:
    base_cluster_multiplier: 3
    base_retrieval_multiplier: 2
    min_cluster_size: 5
    adaptive_thresholds:
      low_memory: 50
      high_memory: 200
  
  embedding:
    batch_size: 100           # 批量补齐每批次数量
    retry_interval: 3600      # 失败重试间隔（秒）
    delay_between_calls: 0.5  # AI调用间隔（避免频率限制）
```

---

## 4. 核心引擎设计

### 4.1 EmbeddingManager（embedding生成管理）

**文件**：`engine/embedding_manager.py`

**核心职责**：
- 为单条记忆生成embedding（保存时）
- 批量补齐历史记忆embedding（启动时）
- 后台定时任务（每小时检查缺失）
- 失败fallback机制（不阻塞主流程）

**关键方法**：

```python
class EmbeddingManager:
    def generate_embedding_for_memory(self, memory_id, content, memory_type):
        """为单条记忆生成embedding"""
        # 1. 调用AI工具生成embedding
        embedding = self.ai_caller.generate_embedding(content)
        
        # 2. 转换为NumPy数组并存储
        embedding_array = np.array(embedding, dtype=np.float32)
        embedding_bytes = embedding_array.tobytes()
        
        # 3. 更新SQLite
        cursor.execute("""
            UPDATE episodes SET embedding = ? WHERE id = ?
        """, [embedding_bytes, memory_id])
        
        return embedding
    
    def batch_generate_missing_embeddings(self, memory_type='episodes'):
        """批量补齐缺失的embedding"""
        # 查询embedding IS NULL的记忆
        # 按importance排序（高价值记忆优先）
        # 循环生成，每次间隔0.5秒
    
    def start_background_generation(self):
        """启动后台embedding补齐任务"""
        # 启动时立即补齐所有历史记忆
        # 每小时检查是否有新的缺失
        # 使用schedule定时任务（类似清理引擎）
```

**设计要点**：
- ✅ 单次失败不阻塞（返回None，后台补齐）
- ✅ 按importance排序优先补齐高价值记忆
- ✅ 避免AI频率限制（间隔0.5秒）
- ✅ 定时任务模式（架构一致性）

### 4.2 SimpleVectorEngine（向量检索引擎）

**文件**：`engine/simple_vector_engine.py`

**核心职责**：
- SQLite BLOB向量存储管理
- NumPy cosine相似度计算
- 按importance预过滤候选记忆
- 提供聚类引擎的候选数据源

**关键方法**：

```python
class SimpleVectorEngine:
    def query_similar_episodes(self, user_id, query_embedding, limit=60):
        """查询相似的情景记忆"""
        # 1. SQLite查询候选（预过滤importance）
        cursor.execute("""
            SELECT id, content, importance_current, valid_access_count, embedding
            FROM episodes 
            WHERE user_id = ? AND embedding IS NOT NULL
            ORDER BY importance_current DESC
            LIMIT ?
        """, [user_id, limit * 2])
        
        # 2. 计算cosine相似度
        query_vec = np.array(query_embedding, dtype=np.float32)
        
        for row in candidates:
            embedding_vec = np.frombuffer(row['embedding'], dtype=np.float32)
            similarity = np.dot(query_vec, embedding_vec) / (
                np.linalg.norm(query_vec) * np.linalg.norm(embedding_vec)
            )
            
        # 3. 按相似度排序返回top-k
        results.sort(key=lambda x: x['similarity'], reverse=True)
        return results[:limit]
```

**设计要点**：
- ✅ 预过滤策略（减少计算量）
- ✅ Cosine相似度（0-1范围，越大越相似）
- ✅ 多检索2倍候选（给聚类更多空间）
- ✅ 统计接口监控embedding覆盖率

### 4.3 ClusteringRetrievalEngine（聚类抑制检索引擎）

**文件**：`engine/clustering_retrieval_engine.py`

**核心职责**：
- 自适应参数计算（根据记忆数量）
- KMeans聚类去冗余
- 每簇选代表 + 累加访问频次
- 双重排序（相似度 + 频次）
- 记录访问（用进废退）

**关键方法**：

```python
class ClusteringRetrievalEngine:
    def retrieve_episodes_with_suppression(self, user_id, query_content, target_k=10):
        """聚类抑制检索情景记忆"""
        # 1. 生成查询embedding
        query_embedding = self.ai_caller.generate_embedding(query_content)
        
        # 2. 自适应参数计算
        params = self._calculate_adaptive_parameters(user_id, target_k)
        
        # 3. 检索候选记忆（total_retrieval = target_k × multiplier × multiplier）
        candidates = self.vector_engine.query_similar_episodes(
            user_id, query_embedding, limit=total_retrieval
        )
        
        # 4. KMeans聚类（cluster_count = target_k × retrieval_multiplier）
        embeddings_array = np.array([c['embedding'] for c in candidates])
        kmeans = KMeans(n_clusters=cluster_count, random_state=42)
        labels = kmeans.fit_predict(embeddings_array)
        
        # 5. 每簇选代表 + 累加valid_access_count
        for cluster_id in np.unique(labels):
            cluster_items = [candidates[i] for i in cluster_indices]
            
            # 选最相似的作为代表
            rep = min(cluster_items, key=lambda x: x['similarity'])
            
            # 累加簇内访问频次（适者生存）
            rep['cluster_valid_access_count'] = sum(
                item['valid_access_count'] for item in cluster_items
            )
        
        # 6. 双重排序去重
        final = self._dual_sort_and_dedupe(representatives, target_k)
        
        # 7. 记录访问（用进废退）
        for result in final:
            self.access_tracker.record_access(result['id'], 'episodes', user_id)
        
        return final
```

**聚类抑制逻辑**：

```
示例：target_k=10, cluster_multiplier=3, retrieval_multiplier=2

步骤1：检索候选
  total_retrieval = 10 × 2 × 3 = 60条

步骤2：KMeans聚类
  cluster_count = 10 × 2 = 20簇
  60条记忆 → 20簇（平均每簇3条）

步骤3：每簇选代表
  每簇选最相似的1条作为代表
  累加簇内valid_access_count（例如：簇内有3条记忆，频次分别为5、3、2 → 累加=10）

步骤4：双重排序
  by_similarity: 按similarity排序，取top-10
  by_frequency: 按cluster_valid_access_count排序，取top-10
  
步骤5：合并去重
  合并两个列表，去重后返回10条
```

**设计要点**：
- ✅ 自适应参数（动态调整倍数）
- ✅ 聚类去冗余（避免返回重复内容）
- ✅ 适者生存（累加簇内频次）
- ✅ 双重排序（相似度和频次各取top-k）
- ✅ Fallback机制（聚类失败降级SQL检索）

---

## 5. 系统集成设计

### 5.1 保存记忆流程（集成embedding生成）

**修改文件**：`engine/sqlite_storage.py`

```python
class SQLiteStorage:
    def save_episode(self, user_id, content, importance, ...):
        """保存情景记忆（Week 9集成embedding）"""
        
        # 1. 保存基础数据（Week 1-8原有）
        memory_id = self._generate_memory_id(content, user_id)
        
        cursor.execute("""
            INSERT INTO episodes (id, user_id, content, ...)
            VALUES (?, ?, ?, ...)
        """, [memory_id, user_id, content, ...])
        
        # 2. 尝试生成embedding（Week 9新增）
        if self.embedding_manager:
            embedding = self.embedding_manager.generate_embedding_for_memory(
                memory_id, content, 'episodes'
            )
            
            if embedding:
                print("✅ 记忆保存成功，embedding已生成")
            else:
                print("⚠️ 记忆保存成功，embedding将在后台补齐")
        
        return memory_id
```

**设计要点**：
- ✅ 非侵入式集成（只添加embedding_manager引用）
- ✅ embedding失败不阻塞保存（后台补齐）
- ✅ 统一保存流程（Week 1-8逻辑不变）

### 5.2 启动流程（新增embedding补齐）

**文件**：`main.py` 或启动脚本

```python
# 初始化数据库
conn = sqlite3.connect('memory-data/memory.db')

# 初始化AI调用器
ai_caller = YourAICaller()

# Week 1-8 引擎（已存在）
cleanup_engine = MemoryCleanupEngine(conn)
cleanup_engine.start_background_cleanup()

# Week 9-12 引擎（新增）
embedding_manager = EmbeddingManager(conn, ai_caller)
embedding_manager.start_background_generation()  # 自动补齐47条历史记忆

clustering_engine = ClusteringRetrievalEngine(conn, ai_caller)

# 存储层集成
storage = SQLiteStorage(conn)
storage.embedding_manager = embedding_manager

print("✅ 系统启动完成：遗忘筛选 + 用进废退 + 聚类抑制检索")
```

**启动时行为**：
1. 启动时立即补齐所有历史记忆embedding（47条）
2. 每小时检查是否有新的缺失embedding
3. 用户无感知，后台自动完成

### 5.3 查询接口（传统 vs 聚类抑制）

**智能切换策略**：

```python
def smart_query(user_id, query_content, limit=10):
    """智能查询策略"""
    
    # 检查embedding覆盖率
    stats = vector_engine.get_embedding_statistics(user_id)
    coverage = stats.get('embedding_coverage', 0.0)
    
    if coverage >= 0.8:
        # 聚类抑制检索
        return clustering_engine.retrieve_episodes_with_suppression(
            user_id, query_content, limit
        )
    else:
        # 传统SQL检索（fallback）
        return traditional_query(user_id, limit)
```

**Fallback逻辑**：
- embedding覆盖率 >= 80% → 聚类抑制检索
- embedding覆盖率 < 80% → 传统SQL检索
- 聚类检索失败 → 自动降级到SQL检索

### 5.4 完整检索流程图

```
用户查询请求
    ↓
┌──────────────────────────────┐
│ ClusteringRetrievalEngine    │
│ ├─ 生成查询embedding         │
│ ├─ 自适应参数计算            │
│ └─ 调用向量引擎              │
└──────────────────────────────┘
    ↓
┌──────────────────────────────┐
│ SimpleVectorEngine           │
│ ├─ SQLite查询候选            │
│ ├─ NumPy cosine相似度        │
│ └─ 返回top-60候选            │
└──────────────────────────────┘
    ↓
┌──────────────────────────────┐
│ ClusteringRetrievalEngine    │
│ ├─ KMeans聚类(20簇)          │
│ ├─ 每簇选最相似代表          │
│ ├─ 累加valid_access_count    │
│ └─ 双重排序去重              │
└──────────────────────────────┘
    ↓
┌──────────────────────────────┐
│ MemoryAccessTracker          │
│ ├─ 记录每次访问              │
│ ├─ 计算衰减后有效次数        │
│ └─ 用进强化：count + 1       │
└──────────────────────────────┘
    ↓
返回10条精选记忆
```

---

## 6. 测试计划

### 6.1 测试文件结构

```
tests/
├─ test_embedding_manager.py          # EmbeddingManager测试（12个）
├─ test_simple_vector_engine.py       # SimpleVectorEngine测试（10个）
├─ test_clustering_retrieval.py       # ClusteringRetrievalEngine测试（15个）
└─ test_retrieval_integration.py      # 系统集成测试（8个）
```

### 6.2 核心测试场景

**EmbeddingManager测试**：
- ✅ 单条记忆embedding生成成功
- ✅ embedding生成失败fallback（返回NULL）
- ✅ 批量补齐历史记忆embedding
- ✅ 后台定时任务启动验证
- ✅ embedding存储/读取正确性

**SimpleVectorEngine测试**：
- ✅ cosine相似度计算正确性（边界值0、1）
- ✅ 预过滤策略有效性（importance阈值）
- ✅ 返回结果按相似度排序
- ✅ 多租户隔离（user_id过滤）
- ✅ embedding统计接口准确性

**ClusteringRetrievalEngine测试**：
- ✅ 自适应参数计算（50/200阈值）
- ✅ KMeans聚类正确性（簇数验证）
- ✅ 每簇选代表逻辑验证
- ✅ 累加valid_access_count正确性
- ✅ 双重排序去重验证
- ✅ Fallback机制触发验证
- ✅ 记录访问（用进废退）验证

**系统集成测试**：
- ✅ 保存记忆 + embedding生成流程
- ✅ 检索记忆 + 记录访问流程
- ✅ 启动时embedding补齐流程
- ✅ 智能切换策略（覆盖率阈值）
- ✅ Week 1-8引擎兼容性（牛顿冷却、清理、访问追踪）

### 6.3 测试预期结果

**总测试数**：45个新增测试  
**预期通过率**：100%  
**总系统测试数**：47（Week 1-8） + 45（Week 9-12） = 92个

---

## 7. 实施计划

### 7.1 Week 9（EmbeddingManager + Schema迁移）

**任务清单**：
```
Day 1-2:
  ✅ 创建 migration_003_retrieval_optimization.sql
  ✅ 执行数据库迁移（添加embedding字段）
  ✅ 更新 config.yaml（新增聚类参数）

Day 3-4:
  ✅ 实现 EmbeddingManager 类
  ✅ 实现 generate_embedding_for_memory()
  ✅ 实现 batch_generate_missing_embeddings()
  ✅ 实现 start_background_generation()

Day 5:
  ✅ 编写 test_embedding_manager.py（12个测试）
  ✅ 验证embedding生成/存储/读取
  ✅ 验证批量补齐逻辑
```

**验证标准**：
- ✅ 47条历史记忆embedding全部补齐
- ✅ embedding正确存储到SQLite BLOB字段
- ✅ 后台定时任务正常运行

### 7.2 Week 10（SimpleVectorEngine）

**任务清单**：
```
Day 1-2:
  ✅ 实现 SimpleVectorEngine 类
  ✅ 实现 query_similar_episodes()
  ✅ 实现 get_memory_embedding()
  ✅ 实现 get_embedding_statistics()

Day 3-4:
  ✅ 编写 test_simple_vector_engine.py（10个测试）
  ✅ 验证cosine相似度计算
  ✅ 验证预过滤策略
  ✅ 验证多租户隔离

Day 5:
  ✅ 性能测试（检索延迟 < 100ms）
  ✅ 边界值测试（embedding=NULL处理）
```

**验证标准**：
- ✅ cosine相似度计算精确（误差 < 0.001）
- ✅ 检索延迟满足性能要求
- ✅ embedding统计接口准确

### 7.3 Week 11（ClusteringRetrievalEngine）

**任务清单**：
```
Day 1-2:
  ✅ 实现 ClusteringRetrievalEngine 类
  ✅ 实现 retrieve_episodes_with_suppression()
  ✅ 实现 _calculate_adaptive_parameters()
  ✅ 实现 _dual_sort_and_dedupe()

Day 3-4:
  ✅ 编写 test_clustering_retrieval.py（15个测试）
  ✅ 验证自适应参数逻辑
  ✅ 验证KMeans聚类正确性
  ✅ 验证双重排序去重
  ✅ 验证Fallback机制

Day 5:
  ✅ 对比优化前后检索质量
  ✅ 验证用进废退机制集成
```

**验证标准**：
- ✅ 聚类抑制检索返回高质量记忆（无重复相似内容）
- ✅ 自适应参数动态调整正确
- ✅ Fallback机制永不崩溃

### 7.4 Week 12（系统集成 + 文档）

**任务清单**：
```
Day 1-2:
  ✅ 修改 sqlite_storage.py 集成embedding_manager
  ✅ 修改启动流程（新增embedding补齐）
  ✅ 实现智能切换策略

Day 3-4:
  ✅ 编写 test_retrieval_integration.py（8个测试）
  ✅ 验证保存 + embedding流程
  ✅ 验证检索 + 访问追踪流程
  ✅ 验证Week 1-8引擎兼容性

Day 5:
  ✅ 更新 memory_evolution_full_implementation_summary.md
  ✅ 更新 README.md（Week 9-12成果）
  ✅ Schema版本更新到v1.3.0
  ✅ Git提交完整代码和文档
```

**验证标准**：
- ✅ 92个测试100%通过
- ✅ Week 1-8引擎无影响（兼容性）
- ✅ 文档更新完整
- ✅ 系统架构完整验证

---

## 8. 核心哲学验证

### 8.1 Week 9-12哲学链扩展

```
完整哲学链（Week 1-12）：

遗忘 → 篮选 → 适者生存 → 用进废退 → 用户隔离 → 检索优化
  ↓      ↓        ↓          ↓          ↓          ↓
牛顿冷却  清理引擎  访问追踪   强化机制    权限验证   聚类抑制
```

**Week 9-12新增验证**：
- ✅ 向量检索：相似度匹配（精准定位相关记忆）
- ✅ 聚类抑制：去冗余（避免返回重复相似内容）
- ✅ 适者生存融合：累加簇内valid_access_count（高频簇权重提升）
- ✅ 用进废退集成：每次检索记录访问（检索过程强化记忆）
- ✅ 双重排序：相似度 + 频次（平衡质量和存活率）

### 8.2 聚类抑制哲学验证

**场景1：相似记忆去冗余**
```
用户查询："开车雨天经验"

传统检索（Week 1-8）：
  返回10条记忆：
    - 记忆A：雨天开车减速（importance=8.0）
    - 记忆B：雨天开车减速（importance=7.5，相似内容）
    - 记忆C：雨天开车减速（importance=6.0，重复）
    ...（7条其他记忆）

问题：3条记忆内容相似，冗余，浪费检索空间

聚类抑制检索（Week 9-12）：
  60条候选 → 20簇 → 每簇选代表
  
  簇1包含：记忆A、记忆B、记忆C（相似内容）
    → 选最相似的记忆A作为代表
    → 累加频次：A(5次) + B(3次) + C(2次) = 10次
  
  返回10条精选记忆：
    - 记忆A（代表簇1，频次=10，权重提升）
    - 9条其他不同簇的代表（内容多样性）

优势：✅ 去冗余 + ✅ 内容多样性 + ✅ 高频簇权重提升
```

**场景2：用进废退融合**
```
用户多次查询"雨天开车"：

Week 1-8：
  每次返回相同记忆（按importance排序）
  记忆A被访问但不强化

Week 9-12：
  每次检索后记录访问（用进废退）
  记忆A的valid_access_count持续增长
  
  第1次查询：
    记忆A valid_access_count = 5.0
  
  第10次查询：
    记忆A valid_access_count = 15.0（衰减后+1累加）
  
  结果：记忆A在聚类时权重更高（簇频次累加=15+3+2=20）

优势：✅ 高频检索的记忆权重持续提升 + ✅ 用进废退强化
```

### 8.3 自适应参数哲学验证

**场景：记忆数量变化**
```
Week 1（初始）：10条记忆
  自适应参数：
    cluster_multiplier = 1.5（降低）
    retrieval_multiplier = 1.2（降低）
  
  检索流程：
    查询10条 → 检索18条候选 → 聚类12簇 → 返回10条
  
  原因：记忆少，避免过度聚类导致簇内记忆不足

Week 12（积累）：500条记忆
  自适应参数：
    cluster_multiplier = 4.5（提高）
    retrieval_multiplier = 2.4（提高）
  
  检索流程：
    查询10条 → 检索108条候选 → 聚类24簇 → 返回10条
  
  原因：记忆多，提高倍数确保内容多样性

优势：✅ 动态适应记忆数量变化 + ✅ 始终保证检索质量
```

---

## 9. 架构演进对比

### 9.1 Week 1-8架构（传统检索）

```
SQLite数据库
├─ episodes表
│  ├─ id, user_id, content
│  ├─ importance_current
│  ├─ cooling_rate_type
│  ├─ valid_access_count
│  └─ last_access_time
│
检索流程：
├─ SQL查询
│  ├─ WHERE user_id = ?
│  ├─ ORDER BY importance_current DESC
│  └─ LIMIT 10
│
├─ MemoryAccessTracker
│  └─ record_access()（用进废退）
│
返回10条记忆（可能包含相似冗余内容）
```

### 9.2 Week 9-12架构（聚类抑制检索）

```
SQLite数据库
├─ episodes表
│  ├─ id, user_id, content
│  ├─ importance_current
│  ├─ cooling_rate_type
│  ├─ valid_access_count
│  ├─ last_access_time
│  └─ embedding (BLOB) ← Week 9新增
│
检索流程：
├─ EmbeddingManager
│  ├─ 生成查询embedding（AI工具）
│  └─ 补齐历史embedding（启动时）
│
├─ SimpleVectorEngine
│  ├─ 查询候选记忆（预过滤）
│  ├─ NumPy cosine相似度计算
│  └─ 返回top-60候选
│
├─ ClusteringRetrievalEngine
│  ├─ KMeans聚类（20簇）
│  ├─ 每簇选代表 + 累加频次
│  ├─ 双重排序去重
│  └─ Fallback机制
│
├─ MemoryAccessTracker
│  └─ record_access()（用进废退）
│
返回10条精选记忆（去冗余、高质量）
```

**架构演进特点**：
- ✅ 非侵入式扩展（Week 1-8引擎无改动）
- ✅ 零额外依赖（SQLite统一管理）
- ✅ Fallback保障（永不崩溃）
- ✅ 自适应参数（动态调整）
- ✅ 用进废退融合（检索过程强化）

---

## 10. 预期成果

### 10.1 代码成果

**新增文件**：
```
engine/embedding_manager.py          # EmbeddingManager引擎
engine/simple_vector_engine.py       # SimpleVectorEngine引擎
engine/clustering_retrieval_engine.py # ClusteringRetrievalEngine引擎
schemas/migration_003_retrieval_optimization.sql  # Schema迁移v1.3.0
tests/test_embedding_manager.py      # EmbeddingManager测试（12个）
tests/test_simple_vector_engine.py   # SimpleVectorEngine测试（10个）
tests/test_clustering_retrieval.py   # ClusteringRetrievalEngine测试（15个）
tests/test_retrieval_integration.py  # 系统集成测试（8个）
```

**修改文件**：
```
engine/sqlite_storage.py             # 集成embedding_manager
schemas/database_schema.sql          # Schema版本v1.3.0
memory-data/config.yaml              # 新增聚类参数配置
docs/memory_evolution_full_implementation_summary.md  # 更新Week 9-12成果
README.md                            # 更新架构和测试信息
```

### 10.2 测试成果

**总测试数**：92个  
- Week 1-8：47个测试 ✅
- Week 9-12：45个新增测试 ✅

**预期通过率**：100%

### 10.3 架构成果

**完整哲学链验证**：
```
遗忘 → 篮选 → 适者生存 → 用进废退 → 用户隔离 → 检索优化

✅ 牛顿冷却科学遗忘
✅ 自动筛选淘汰低价值记忆
✅ 高频访问记忆持续强化存活
✅ 多租户安全隔离用户空间
✅ 聚类抑制去冗余优化检索质量
```

**架构特性**：
- ✅ 零额外依赖（SQLite + NumPy + scikit-learn）
- ✅ 非侵入式扩展（Week 1-8引擎兼容）
- ✅ Fallback机制（系统永不崩溃）
- ✅ 自适应参数（动态调整检索策略）
- ✅ 用进废退融合（检索过程强化记忆）

---

## 11. 实施风险与应对

### 11.1 AI工具调用风险

**风险**：
- AI工具embedding生成失败
- AI调用频率限制
- embedding维度不一致

**应对**：
- ✅ Fallback机制：生成失败存NULL，后台补齐
- ✅ 调用间隔：每次生成间隔0.5秒
- ✅ 维度检查：存储前验证维度一致性

### 11.2 性能风险

**风险**：
- NumPy检索延迟过高（大规模记忆）
- KMeans聚类计算耗时

**应对**：
- ✅ 预过滤策略：按importance预过滤减少计算量
- ✅ 自适应倍数：记忆少时降低倍数减少计算
- ✅ 性能监控：测试验证延迟 < 100ms

### 11.3 兼容性风险

**风险**：
- Week 1-8引擎集成失败
- Schema迁移破坏现有数据

**应对**：
- ✅ 非侵入式设计：Week 1-8引擎无需改动
- ✅ Schema迁移测试：验证ALTER TABLE不影响现有字段
- ✅ 集成测试：验证牛顿冷却、清理、访问追踪功能正常

### 11.4 数据完整性风险

**风险**：
- embedding BLOB字段损坏
- 批量补齐遗漏部分记忆

**应对**：
- ✅ 完整性检查：定期验证embedding字段可正确解码
- ✅ 补齐验证：启动时统计embedding覆盖率
- ✅ 后台任务：每小时检查缺失embedding自动补齐

---

## 12. 总结

### 12.1 设计核心思想

**零额外依赖**：SQLite + NumPy + scikit-learn，符合Week 1-8架构风格

**非侵入式扩展**：Week 1-8引擎无需改动，只添加embedding_manager引用

**Fallback保障**：embedding生成失败不阻塞保存，聚类失败降级SQL检索

**自适应参数**：根据记忆数量动态调整检索倍数，保证质量

**用进废退融合**：检索过程记录访问，强化高频检索的记忆

### 12.2 预期效果

**检索质量提升**：
- 减少相似冗余记忆返回
- 提高内容多样性
- 平衡相似度和频次权重

**系统可靠性**：
- 智能切换策略（embedding覆盖率阈值）
- Fallback机制永不崩溃
- Week 1-8引擎兼容性保障

**架构一致性**：
- 定时任务模式类似清理引擎
- 单存储架构避免复杂性
- 配置驱动参数灵活调整

### 12.3 下一步

设计文档已完成，待用户审查。审查通过后将进入实施阶段：

1. 使用 writing-plans skill 创建详细实施计划
2. 按Week 9-12任务清单逐步实施
3. 测试验证每个引擎功能
4. 系统集成测试验证完整流程
5. 更新文档总结Week 9-12成果

---

**文档版本**: v1.0  
**创建日期**: 2026-04-14  
**状态**: 设计完成，待用户审查  
**预期实施周期**: Week 9-12（4周）