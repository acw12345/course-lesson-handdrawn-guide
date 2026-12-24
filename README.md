# course-lesson-handdrawn-guide

一个 AI Agent Skill：根据课程章节目录（截图或文字）和随堂参考文档，为**指定的单个小节**生成严格不超纲的学习材料，最终交付一份**手绘笔记本风格、可离线打开的交互式 HTML 学习指南**。

## 功能

- **零超纲**：只讲当前小节，目录中后续知识点一律不提前展开。
- **双课型适配**
  - 实战编码课：配套极简、可运行的代码样例，并记录真实运行日志。
  - 概念 / 文档提炼课：多源交叉提炼精华，配极简静态标本。
- **交互式手绘指南**：代码点读器、动画时序图、情景卡、"讲给别人听"试讲卡、毕业考与清单，学习进度和草稿保存在浏览器本地。
- **自带脚手架与质检脚本**：一键生成指南骨架、打包源码、静态自检。

## 目录结构

```
course-lesson-handdrawn-guide/
├── SKILL.md        # Skill 入口（执行流程与规则）
├── assets/         # 样式、交互引擎与 HTML/数据模板
├── references/     # 教学法、组件规范、验收清单
└── scripts/        # 脚手架、源码打包、质检脚本（Python）
```

## 安装

把本仓库克隆到项目的 skills 目录下即可，例如：

```bash
git clone https://github.com/<your-name>/course-lesson-handdrawn-guide.git .agents/skills/course-lesson-handdrawn-guide
```

## 使用

在 Agent 对话中发送课程目录（截图或文字）和参考资料，并指明要学习的小节，Agent 会自动调用本 Skill。详细流程见 [SKILL.md](./SKILL.md)。

## 依赖与说明

- Python 3（运行 `scripts/` 下的脚本）
- 指南使用 **AaManYuShouXieTi-2** 手写体，本仓库**不附带字体文件**，请自行下载安装；未安装时会自动回退到楷体，不会弹出任何提示。生成的指南页面左侧有「正文字体」按钮，可整页切换 手写体 / 楷体 / 黑体。
