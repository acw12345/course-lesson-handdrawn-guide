---
name: course-lesson-handdrawn-guide
description: >-
  根据课程章节授课目录（截图或文字）及随堂参考文档，为当前指定的单个小节生成严格不超纲的学习产出：
  实战编码课配套极简可运行样例，概念/文档提炼课配套多源精华提炼与极简静态标本；
  统一交付采用 AaManYuShouXieTi-2 手写体、手绘笔记本风格的离线交互式 HTML 学习指南（自然融入痛点推演与“讲给别人听”开口试讲巩固，不显露任何学习法标签）。
  当用户发来课程目录、参考链接/PPT，希望一步步吃透某一小节、或为下一小节生成样例与手绘学习文档时使用。
---

# 课程单节手绘交互式 HTML 学习指南生成器

本技能将课程目录中的**单个小节**转化为严密配套、离线可用的手绘笔记本学习指南（`<lesson_dir>/guide/学习指南.html`，字体 `AaManYuShouXieTi-2`），并按课型自动匹配极简可运行样例或精简静态标本。

---

## 技能分层资源索引（按需查阅，不重复造轮子）

- **教学法、双课型适配与零超纲铁律**：[references/pedagogy-and-scope.md](./references/pedagogy-and-scope.md)
- **站点结构、交互组件契约与 SVG/进度避坑**：[references/guide-architecture-and-schema.md](./references/guide-architecture-and-schema.md)
- **实测与浏览器可视化验收清单**：[references/verification-checklist.md](./references/verification-checklist.md)
- **可复用样式、通用引擎与骨架模板**：[assets/style.css](./assets/style.css)、[assets/engine.js](./assets/engine.js)、[assets/guide-data.template.js](./assets/guide-data.template.js)、[assets/guide.template.html](./assets/guide.template.html)
- **自动化脚手架与质检脚本**：[scripts/scaffold_guide.py](./scripts/scaffold_guide.py)、[scripts/build_code_data.py](./scripts/build_code_data.py)、[scripts/validate_guide.py](./scripts/validate_guide.py)

---

## 两条不可违背的铁律

1. **零超纲锁箱**：目录中排在当前小节之后的所有知识点一律锁箱，绝不提前展开或剧透；若提供参考仓库，先查 `git log --oneline` 定位当前小节历史 commit。
2. **润物细无声（零方法论标签）**：指南中自然做好“从痛点推演”和“沿途轻停顿 + 开口试讲巩固”，但**严禁在面向用户的文档里出现“第一性原理”“费曼学习法”“费曼”等任何学习法称呼**。

---

## 标准执行流程

### 第 1 步：锁定边界与判断课型
先阅读 [references/pedagogy-and-scope.md](./references/pedagogy-and-scope.md)，从课程目录锁定本节唯一核心与后续锁箱清单，并判断本节属于**课型 A（实战编码课）**还是**课型 B（概念入门 / 多文档提炼课）**。

### 第 2 步：准备配套材料（按课型二选一）
- **课型 A（实战编码课）**：在章节目录下新建带序号独立文件夹，编写极简生活化可运行样例（积木注释 + 黄金位 Log），`uv sync` 实跑全部正常/异常路径与动手实验室破坏性实验，记录逐字准确报错（绝不脑补）。
- **课型 B（概念 / 文档提炼课）**：按本节边界从参考链接/文档交叉提炼精华（若拼图 PPT 截图被压缩模糊，绝不脑补，交付时如实提示）；不硬凑假服务端和假日志，可配 1 个 10~20 行极简静态标本用于“眼见为实”。

### 第 3 步：初始化手绘指南目录
```powershell
python ".agents/skills/course-lesson-handdrawn-guide/scripts/scaffold_guide.py" "<lesson_dir>"
```

### 第 4 步：打包真实源码 / 标本（如有 `.code-reader`）
```powershell
python ".agents/skills/course-lesson-handdrawn-guide/scripts/build_code_data.py" "<lesson_dir>" key1=path1 --print-lines
```

### 第 5 步：编写 `guide-data.js` 与 `学习指南.html`
按 [references/guide-architecture-and-schema.md](./references/guide-architecture-and-schema.md) 填充：
- 设置本节唯一 `storageKey`；增量修改已有指南时保留既有 `ch`/`data-q`/`data-k` ID，不丢用户进度。
- 复用内置组件（点读器 `.code-reader`、动画时序图 `.seq`、情景卡 `details.reveal`、沿途轻停顿 `.talk-card.quick` 与独立「试着讲给别人听」站 `.talk-card`、毕业考与清单）；严格遵守 SVG 避坑规范。

### 第 6 步：静态自检与浏览器验收
1. 运行静态自检（含零方法论标签、行号、试讲草稿 ID 与 SVG 陷阱检查）：
   ```powershell
   python ".agents/skills/course-lesson-handdrawn-guide/scripts/validate_guide.py" "<lesson_dir>"
   ```
2. 按 [references/verification-checklist.md](./references/verification-checklist.md) 启临时本机 HTTP 服务，调用 `browser` 子代理（默认 `Model: "flash"`）验收字体、零报错、SVG、交互与草稿持久化，通过后关闭临时服务。

### 第 7 步：清晰交付
提供可点击 `file://` 链接，提醒可直接双击离线打开 HTML 指南（若为增量更新则提示直接刷新页面即可保留进度），按用户节奏等待进入下一小节。
