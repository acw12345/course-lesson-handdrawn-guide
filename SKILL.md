---
name: course-lesson-handdrawn-guide
description: >-
  根据课程章节授课目录（截图或文字）及随堂参考文档，为当前指定的单个小节生成严格不超纲的学习产出：
  实战编码课配套极简可运行样例，概念/文档提炼课配套多源精华提炼与极简静态标本；
  统一交付手绘笔记本风格的离线交互式 HTML 学习指南（默认 AaManYuShouXieTi-2 手写体，支持正文字体切换，自然融入痛点推演与开口试讲巩固，不显露学习法标签）。
  当用户发来课程目录、参考链接/PPT，希望一步步吃透某一小节、或为下一小节生成样例与手绘学习文档时使用。
  不要用于开发生产业务代码、修改无关仓库或撰写通用项目 README / API 文档。
---

# 课程单节手绘交互式 HTML 学习指南生成器

本技能将课程目录中的**单个小节**转化为严密配套、离线可用的手绘笔记本学习指南（`<lesson_dir>/guide/学习指南.html`），并按课型自动匹配极简可运行样例或精简静态标本。

以下相对路径均以本技能目录（`.agents/skills/course-lesson-handdrawn-guide/`）为基准。**脚本当黑盒用**：不确定参数先跑 `--help`，不需要读源码。

---

## 两条不可违背的铁律

1. **零超纲锁箱**：目录中排在当前小节之后的所有知识点一律锁箱，绝不提前展开或剧透；若提供参考仓库，先查 `git log --oneline` 定位当前小节历史 commit，绝不直接照抄 `HEAD`。
2. **润物细无声（零方法论标签）**：指南中自然做好“从痛点推演”和“沿途轻停顿 + 开口试讲巩固”，但**严禁在面向用户的文档里出现“第一性原理”“费曼学习法”“费曼”等任何学习法称呼**。

---

## 踩坑清单（Gotchas —— 靠常识必错的真实暗坑）

- **清单与掌握度红线**：掌握度由 `engine.js` 按 **章节 40% + 小测 50% + 精选核心清单 10%** 加权计算（开口试讲纯自由练习，不绑进度）。末尾核心清单严格控制在 **4~6 条**，绝不铺 15~20 条细碎打勾表；终点站题数不超过总题数 50%，保证进终点站前掌握度已自然走到 70%~75%。
- **清单/自查勾 `<label>` 禁用 `flex`**：`<label>` 设 `display: flex` 且内含 `<code class="i">` 时，文本和 `<code>` 会被压成单字竖排细条。必须复用 `assets/style.css`（`block/inline-block + absolute checkbox`），不要手写覆盖。
- **SVG 水平 `<line>` 消失陷阱**：绝不将水平 `<line y1==y2>` 单独包进 `filter="url(#rough)"`（Chromium `objectBoundingBox` 高度为 0 会整条裁没），自定义箭头一律用微弧 `<path>`。
- **手写体偏宽与整页字体变量**：手写体比常规字体宽 25%~35%，自定义 SVG `<rect>` 必须多留余量、时序图角色名 ≤8 个汉字；所有 SVG 文字用 `font-family: var(--hand-font)`，以便侧边栏「正文字体」三挡统一切换。
- **多语言点读器**：`engine.js` 会按 `data-label` 后缀（或显式 `data-lang="py|md|json|yaml|xml|sh|text"`）自动切换高亮，编写 `SKILL.md` / `JSON` / `XML` 标本时务必填准 `data-label` 或 `data-lang`。

---

## 标准执行流程

### 第 1 步：锁定边界与判断课型
先按需阅读 [references/pedagogy-and-scope.md](./references/pedagogy-and-scope.md)，从课程目录划清「已学前置 / 本节唯一核心 / 后续锁箱」，并确定属于**课型 A（实战编码课）**还是**课型 B（概念入门 / 多文档提炼课）**。

### 第 2 步：准备配套材料（按课型二选一）
- **课型 A（实战编码课）**：新建带序号独立目录，编写极简生活化可运行样例（积木注释 + 黄金位 Log），`uv sync` 实跑全部正常/异常路径与动手实验室破坏性实验，逐字记录真实报错（绝不脑补）。
- **课型 B（概念 / 文档提炼课）**：按本节边界多源提炼精华（若竖拼 PPT 截图模糊不可辨认，绝不臆测，交付时坦诚提醒）；不造假服务端和假日志，可配 10~20 行极简静态标本供点读器展示。

### 第 3 步：初始化手绘指南目录
```powershell
python ".agents/skills/course-lesson-handdrawn-guide/scripts/scaffold_guide.py" "<lesson_dir>"
```

### 第 4 步：打包真实源码 / 标本（如有 `.code-reader`）
```powershell
python ".agents/skills/course-lesson-handdrawn-guide/scripts/build_code_data.py" "<lesson_dir>" key1=path1 --print-lines
```

### 第 5 步：编写 `guide-data.js` 与 `学习指南.html`
动笔前先阅读 [references/guide-architecture-and-schema.md](./references/guide-architecture-and-schema.md)，严格对齐站点结构、组件契约与唯一 `storageKey`（增量迭代已有指南时保留既有 `ch`/`data-q`/`data-k` ID，不丢用户进度）。

### 第 6 步：双层校验闭环（静态自检 → 浏览器三屏验收）
1. **静态体检（改到零错误且零告警为止）**：
   ```powershell
   python ".agents/skills/course-lesson-handdrawn-guide/scripts/validate_guide.py" "<lesson_dir>" --strict
   ```
   - 出现 `errors` 或 `warnings`（含清单超 6 条、SVG 文字估宽溢框、锚点断裂等）时，逐条修正并重跑，直到 `ok` 全绿通过。
2. **浏览器真机验收**：仅在静态体检通过后，阅读 [references/verification-checklist.md](./references/verification-checklist.md)，启临时本机 HTTP 服务并委派 `browser` 子代理（默认 `Model: "flash"`）跑完 DOM 几何自动体检与三屏（首屏 + 核心 SVG + 底部毕业考与清单）肉眼核查，通过后关闭临时服务。

### 第 7 步：清晰交付
提供可点击 `file://` 链接，提醒可直接双击离线打开 HTML 指南（若为增量更新则提示刷新即可保留进度），按用户节奏等待进入下一小节。
