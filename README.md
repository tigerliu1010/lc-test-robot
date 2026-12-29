# LC- Test- Robot

**简体中文** · [English](README.en.md) · [示例报告](examples/sample-report.md) · [正式版本](https://github.com/tigerliu1010/lc-test-robot/releases)

[![Skill checks](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml)

**适合 Vibe Coding 项目的全自动化回归测试。** 每次用自然语言改完功能后，给 Codex 一句话，让它检查最近的改动、设计用例、调用本地工具执行测试，再生成带复现证据、风险等级和体验改进建议的报告。

```text
$lc-test-robot 测试我刚改的功能。自动找出受影响的流程，跑一遍正常操作、边界和异常恢复，告诉我哪些问题会阻止发布。
```

即使项目还没有完整的 PRD，也可以从用户任务和现有界面开始，报告会标明哪些预期属于假设。全自动执行需要可运行的应用、可用的测试工具和相应权限。依赖真机、人工授权或未接入的外部服务时，报告会单列未完成的检查。

假设产品规定“最多保存三条，提交第四条时才提示”。测试既要确认第四条没有覆盖旧数据，也要追问用户是否应该在填写前看到剩余名额。前者可以验收通过，后者仍可作为设计建议进入报告。

## 安装与调用

从 [Releases](https://github.com/tigerliu1010/lc-test-robot/releases) 下载正式版 ZIP，把解压得到的 `lc-test-robot` 目录放入本机 Codex 技能目录，确认 `SKILL.md` 就在该目录下。

也可以克隆仓库，跟踪主分支更新。以下命令适用于 macOS 和 Linux，已有同名技能时请先核对来源和本地修改。

```sh
git clone https://github.com/tigerliu1010/lc-test-robot.git "${CODEX_HOME:-$HOME/.codex}/skills/lc-test-robot"
```

在目标应用项目中开启新会话，输入以下任一请求。

```text
$lc-test-robot 用 L1 复测本次搜索修复，核对删除、返回和刷新后的结果。
$lc-test-robot 按 PRD 做标准回归，分别给出产品、用户和外部视角的结论。
$lc-test-robot 做 L3 发布评审，重点检查账号切换、数据恢复和无障碍，标明未测项。
```

## 如何选择测试深度

| 模式 | 适用场景 | 主要工作 |
| --- | --- | --- |
| L1 轻量回归 | 小改动 | 复跑相关用例，检查关键路径与高风险反例 |
| L2 标准回归（默认） | 功能迭代 | 验证业务闭环、限制条件、失败恢复和界面体验 |
| L3 深度评审 | 发布准备 | 评估跨端差异、持久化、性能、辅助技术和实际使用价值 |

[平台指引](references/platforms.md) 涵盖 iPhone、iPad、macOS、Android、HarmonyOS、Web 与 Windows。具体覆盖取决于项目、已安装的驱动、授权和设备。Skydive 是可选工具，仓库不附带第三方软件。报告会区分真机、模拟器、浏览器视口、组件测试和静态评审。

## 报告与复测

[查看脱敏示例报告](examples/sample-report.md)。演示网页删除一条短句后，如果马上新增一条，刷新后一切正常。如果不再新增就直接刷新，被移除的短句却会再次出现。报告将桌面和窄屏上的两次失败归为同一个 P1 缺陷，并单列一条符合需求但值得优化的体验建议。

[样例数据](examples/sample.json)和[观察记录](examples/observations.json)只含合成短句及测试结果。在仓库根目录运行以下命令可重建报告。每次运行请使用新的输出文件名。

```sh
python3 scripts/robot.py report examples/sample.json examples/report.md
```

- [测试方法](references/cases.md) 包含正常流程、卡控边界、特殊交互、隐私、数据恢复与可用性评审。
- [报告格式和示例](references/report.md) 说明如何按 P0 至 P3 分级，关联需求、操作、结果和证据。复用基线时清空旧结果，未复核的问题继续开放。
- [报告脚本](scripts/robot.py) 使用 Python 3.9+ 标准库，支持环境探测、建立记录、检查关联和生成报告。应用测试由 Codex 调用项目工具执行。

## 自动化检查

[GitHub Actions](https://github.com/tigerliu1010/lc-test-robot/actions/workflows/ci.yml) 在分支推送和拉取请求时，使用 Linux、macOS 与 Windows 检查技能文件、报告脚本和示例一致性。可在仓库根目录运行相同的测试，无需设备或账号。

```sh
python3 -B -m unittest discover -s tests -v
```

## 数据与权限

优先使用测试账号、隔离设备和合成数据。外发、真实支付及生产数据变更需要明确授权。提交 Issue 前请移除凭据、账号、位置、设备标识及未公开的产品资料。将报告存入其他项目时，请在该项目单独配置忽略规则。

## 许可证

本仓库以 [MIT License](LICENSE) 发布。分发副本或实质性部分时请保留版权及许可声明。第三方工具、被测应用及其素材各自适用原有许可。
