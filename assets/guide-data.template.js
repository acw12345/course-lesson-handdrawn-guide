/* ==========================================================
   本小节学习指南的交互数据（与 engine.js 解耦）
   填写说明：
     - storageKey: 每小节必须唯一（务必替换默认值），避免 localStorage 进度串台
     - notes:      代码点读器讲解，键名对应 HTML 里的 data-notes="..."
                   每条格式：[起始行号, 结束行号, "HTML 讲解文本"]（行号必须与真实源码 1-based 对齐）
                   点读器会根据 data-label 文件后缀（或显式 data-lang="py|md|json|yaml|xml|sh|text"）自动高亮
     - seq:        步进动画时序图，键名对应 HTML 里的 data-seq="..."
                   t 取值：c2s(左→右) / s2c(右→左) / c(左自循环) / s(右自循环) / cut(断开连接)
     - seqActors:  可选，覆盖某个时序图左右角色名称（控制在 ≤8 个汉字内防溢框）
     - logs:       日志侦探条目，键名对应 HTML 里的 data-logs="..."（概念课留空对象 {}）
                   w 取值：s(服务端) / c(客户端) / u(框架自带)
   ========================================================== */
window.GUIDE_DATA = {
  storageKey: "lesson-00-template-v1",
  defaultActors: ["客户端", "服务端"],
  logWho: {
    s: "我们的服务端 LOG",
    c: "我们的客户端 LOG",
    u: "运行时 / 框架自带",
  },
  notes: {
    s_block1: [
      [1, 1, `在这里填写第 1 行的逐行讲解，支持 <code class="i">行内代码</code> 与 <span class="hl">荧光笔高亮</span>。`],
    ],
  },
  seqActors: {},
  seq: {
    demo_flow: [
      { t: "c2s", label: "发送一条消息", note: `对应 client.py 第 X 行：发出请求。` },
      { t: "s", label: "服务端处理", note: `对应 server.py 第 Y 行：处理业务逻辑。` },
      { t: "s2c", label: "返回结果", note: `对应 server.py 第 Z 行：写回结果。` },
    ],
  },
  logs: {
    server: [
      {
        w: "s",
        text: "[服务端 LOG] 启动完成",
        ref: "server.py 第 1 行",
        why: "启动位日志：确认程序已经成功启动。",
      },
    ],
    client: [
      {
        w: "c",
        text: "-> 发送请求",
        ref: "client.py 第 1 行",
        why: "客户端入口日志：打印发出的原始数据。",
      },
    ],
  },
};
