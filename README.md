# AI Embedded Workflow

[![Host regression](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml/badge.svg?branch=main)](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)

**从一次 ADC 移位错误，到一张碰触后打开网页的 NFC 卡。** 三个独立项目展示同一个工程问题：AI 参与开发后，怎样证明改动符合预期？

[HIL 平台](docs/hil.md) · [搭建与使用](docs/setup.md) · [测试报告](#v12-自动化测试报告) · [调试曲线](#agent-板上调试曲线) · [板卡设计](#cloudtap-r3-板卡设计) · [快速复现](#快速复现) · [Agent 工作流](docs/workflow.md) · [验证记录](docs/evidence.md) · [Actions 配置](.github/workflows/host.yml) · [历史 PR](https://github.com/cyx7675/WXSC/pull/1)

| 项目 | 关键问题 | 可运行的测试 | 实物验证边界 |
|---|---|---|---|
| [CRT-WXSC](samples/stm32) · STM32 / FreeRTOS | 一个移位错误会破坏哪些数据？ | [协议回归](samples/stm32/tests/protocol.c) · [注入错误](tests/mutation.py) | ST-LINK 与 E34 接收端同步采集，串口完整性未通过 |
| [i.MX6ULL](samples/ota) · Linux A/B OTA | 尝试次数用完后，调用方会看到什么？ | [内存状态机](tests/ota.c) | 未操作分区、看门狗或真实启动程序 |
| [CloudTap](docs/nfc-web.md) · NFC × Web | 如何让碰卡触发一次迎接，同时保护用户数据？ | [网页入口回归](tests/nfc.cjs) · [服务端验证记录](docs/nfc-web.md#本地服务端回归) | 本地权限与 30 种组合通过，公网 HTTPS 和实卡联调待验 |

## V2.0 · CRT-WXSC 被动 HIL

[搭建与验收](docs/hil.md) · [双通道采集](hil/device.py) · [自动判定](hil/verify.py) · [故障用例](hil/test_hil.py)

从仓库根目录运行 `python -B hil/run.py simulate` 即可进行无板演练。只读模式将 ST-LINK 的 FreeRTOS 业务计数与 USART2 二进制遥测对照，单独保存原始数据、退出码与报告。

| 证据层 | 当前验证范围 |
|---|---|
| 模拟与 CI | 串口分块、CRC、丢帧、错序、重复、计数停滞、镜像不匹配和执行边界 |
| 历史 RAM 回放 | 59.997 秒未达标，61.012 秒通过，分别判定 |
| 同步真机采集 | 已完成 180 秒联测，RTOS PASS、串口 FAIL、数量对照 BLOCKED |

### E34 断流与恢复 · 从实测到回归

两次手动复位接收端后均重新收到有效帧。第二次断流期间，连续 12 个完整秒内板上 ADC DMA 启动计数增加 **2,399**，接收端为 **0 字节**。恢复后仍有序号跳变，故障原因待两端同步抓取确认。

[查看完整实验与选帧依据](docs/e34-recovery.md) · [四段脱敏帧](hil/fixtures) · [回归测试](hil/test_recovery.py) · [CI 记录](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)

![180 秒内板上计数、接收字节和跳号次数](docs/assets/e34-timeline.svg)

运行 `python -B hil/test_recovery.py`。两段连续数据应通过，两段恢复初期的数据应被拒绝。四项测试通过表示解析器正确识别了异常，无线链路仍需排查。

## V1.3 · 在自己的项目里复用

[环境搭建与使用方法](docs/setup.md) · [六张 Agent 任务卡](templates/tasks.md) · [工程规范](AGENTS.md) · [工程 Profile](templates/profile.md) · [验收报告模板](templates/evidence.md)

先在仓库根目录运行 `python tools/doctor.py`（Linux 用 `python3`），再按下方「快速复现」启动回归。若使用支持仓库 Skill 的客户端，可直接复制下面的任务。

> 用 `$embedded-host-regression` 运行 STM32 主机回归，证明测试能抓住 ADC 移位错误。报告基线、失败断言和外层退出码，不连接设备。

| 何时使用 | 仓库级 Skill | 交付物 |
|---|---|---|
| 接手陌生项目 | [embedded-profile-audit](.agents/skills/embedded-profile-audit/SKILL.md) | 有出处的工程参数、冲突和阻塞项 |
| 检查代码行为 | [embedded-host-regression](.agents/skills/embedded-host-regression/SKILL.md) | 正常输入、反例及实际退出码 |
| 解读板上数据 | [embedded-trace-review](.agents/skills/embedded-trace-review/SKILL.md) | 曲线能支持的结论和需要补采的证据 |
| 提交前整理结果 | [embedded-change-brief](.agents/skills/embedded-change-brief/SKILL.md) | 按版本区分的验证矩阵、风险和回退方案 |

这些 Skill 是本仓库为三个案例编写的独立说明。可单独复制到其他工程，使用前替换项目路径与验证命令。CI 检查文件结构及主机测试，不调用模型。

## CRT-WXSC 团队分工

[WXSC](https://github.com/cyx7675/WXSC) 是我们共同开发的项目。本仓库由 LJR3333 维护，选取下位机的协议处理、故障注入和自动化回归作为展示案例。

| 成员 | 负责内容 |
|---|---|
| [LJR3333](https://github.com/LJR3333) | STM32 下位机固件开发，包括 FreeRTOS 任务、传感器采集和通信 |
| [cyx7675](https://github.com/cyx7675) | 上位机开发，将上位机与下位机代码整合到 WXSC 项目仓库 |

## V1.2 自动化测试报告

**2026-12-18 · Windows 主机回归 3/3 通过**　[Ubuntu 三组测试记录](https://github.com/LJR3333/AI-Embedded-Workflow/actions/runs/50301880085) · [最新 CI](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml) · [完整验证记录](docs/evidence.md)

| 测试入口 | 自动检查了什么 | 结果 |
|---|---|---|
| [STM32](tests/mutation.py) | CRC、报文布局、4096 组伪随机 ADC 向量。临时副本把右移 4 位改为 3 位，固定向量断言成功拦截 | PASS |
| [Linux OTA](tests/ota.c) | 内存模拟 A/B 试启动、回退、写失败和错误槽确认。次数耗尽时选回 B 且返回 `-1`，仍需核对调用方处理 | PASS |
| [NFC Web](tests/nfc.cjs) | 模拟浏览器访问 `#nfc`，核对路径与查询参数保留、重复消费保护和再次进入 | PASS |

下方曲线来自此前的独立板上观测。CI 只运行主机测试，不连接开发板。

## Agent 板上调试曲线

2026-12-14，Agent 先核对板上固件与 AXF 装载段，再通过 ST-LINK 只读采集运行中的 RAM 和寄存器。采集期间未停核、复位或烧录。

### IMU 动起来后，六轴数据有没有响应？

![手动移动 IMU 时三轴角速度与加速度的时间曲线](docs/assets/imu-motion.png)

**动态响应 PASS。** 18.045 秒内记录 626 个快照，三轴角速度均出现正负变化。CAN1 接收计数增加 7216，加速度与角速度解析计数各增加 3608。USB 随后断开，统计仅覆盖图中这段时间。

**帧配对待核实。** 异步读取 RAM 无法确认每对数据来自同一采样时刻。下一步需要带时间戳的 CAN 总线抓包。

### ADC 十通道有没有持续搬运？

![十通道 ADC 对比图，蓝色为 DMA 原始值，橙色为任务输出，绿色为离线参考](docs/assets/adc-dma.png)

**DMA 搬运 PASS。** 20 秒内采集 5581 个快照，十路原始值和任务输出均有变化。每秒都观察到 DMA 剩余计数 1–10，1117 次状态抽查未发现 DMA 错误或 ADC 溢出。

蓝线和橙线来自板上实测。**绿线是主机离线计算的 EMA 参考值**，该版固件未启用平滑。验证输入精度仍需逐路施加已知电压。

<details>
<summary>FreeRTOS 复测记录 · 第一次为什么未通过？</summary>

2026-12-15 的验收要求单次覆盖至少 60 秒。首轮只有 59.997 秒，判定 FAIL。仅延长采集窗口后重新采样，第二轮覆盖 61.012 秒，306 个快照之间的 305 段业务计数均推进，判定 PASS。两轮数据独立统计。

</details>

## CloudTap R3 板卡设计

![CloudTap R3 正反面设计图，正面三处发光位置与背面元件布局](docs/assets/cloudtap-r3.png)

**产品路径**　手机碰卡 → 读取网址 → 进入 `/#nfc` → 播放迎接动画 → 身份验证。上图是正反面设计稿，尚无实物点灯或手机读卡结论。

原理图与 PCB 网表核对覆盖 **10 个元件、26 个引脚**。布线检查保留 D006 铺地提醒，设计时为 NFC 线圈区域留空。后续需用样板测量读卡距离、点灯表现和手机跳转。

<details>
<summary>展开查看 PCB 叠层与天线走线</summary>

![CloudTap R3 顶视叠层图，蓝色为外围线圈走线，底面图案在顶视下呈镜像](docs/assets/cloudtap-pcb.png)

</details>

## CloudTap Web 进度

手机打开带 `#nfc` 的网址时，网页播放迎接动画并移除标记。刷新页面不会重复触发，再次碰卡仍可进入。卡片只提供入口，私人内容由服务端按身份授权。

| 验证环节 | 最新证据 |
| --- | --- |
| 公开样例 | [入口测试](tests/nfc.cjs)覆盖重复访问、历史记录和查询参数保留，可运行 `node tests/nfc.cjs` 复现 |
| 私有应用 | Node.js + SQLite 本地回归通过，覆盖验证码尝试上限、权限隔离、重启恢复和双人互动的 30 种组合 |
| 云端与样板 | 已配置服务和 Caddy，本机 HTTP 返回 308。上次公网验证超时，证书、手机跳转与 R3 射频效果待验 |

[查看测试条件与端到端验收步骤](docs/nfc-web.md) · [查看公开 CI](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)

## 快速复现

需要 Python 3.10+、Node.js 24 和 C 编译器。无第三方 Python 或 npm 依赖。测试只在主机运行，不接板、不访问网站、不写卡。

**Windows** 在 Visual Studio Developer PowerShell 中进入仓库根目录，运行

```powershell
.\start.cmd
```

**Linux** 在装有 cc 的终端中运行

```sh
sh check.sh
```

只看某个案例可在命令后加 `stm32`、`ota` 或 `nfc`。全量执行应依次看到 `PASS stm32`、`PASS ota`、`PASS nfc`，退出码为 0。任一编译或断言失败都会返回非零。OTA 输出的 `rc=-1` 是被测函数的返回值，详见[边界分析](docs/evidence.md#linux-ota)。

## 三条研发路径

```mermaid
flowchart TD
    A[冻结需求与验收条件] --> B[Agent 核对工程和权限]
    B --> C[STM32 · 协议与故障注入]
    B --> D[Linux · A/B 试启动]
    B --> E[NFC · PCB 与网页入口]
    C --> F[主机回归与 CI]
    D --> F
    E --> F
    F --> G{断言是否通过}
    G -->|失败| H[保存失败证据并缩小范围]
    H --> A
    G -->|通过| I[按项目单独授权实物验证]
    I --> J[归档版本、条件、结果与缺口]
```

三个案例共享验证流程，各自独立运行。CloudTap 的产品链路是无源卡 → 手机读网址 → 网页迎接 → 身份验证 → 双人互动。STM32 和 i.MX6ULL 无需接入这张卡。

## 最快看懂 CI 的方式

打开 CRT-WXSC 的 [PR #1](https://github.com/cyx7675/WXSC/pull/1)，按顺序看三次运行。中间一次故意把 ADC 右移 4 位改为 3 位，目的是检查测试能否拒绝错误。

[正常通过](https://github.com/cyx7675/WXSC/actions/runs/49499234116) → [注入错误后失败](https://github.com/cyx7675/WXSC/actions/runs/49499338780) → [恢复后通过](https://github.com/cyx7675/WXSC/actions/runs/49499423246) · [测试摘要](https://github.com/cyx7675/WXSC/actions/runs/49500490235)

[原始 C 测试](https://github.com/cyx7675/WXSC/blob/f4685252e5519cdfc0918f1398a51f19a11d7b10/tests/protocol.c) · [原始工作流](https://github.com/cyx7675/WXSC/blob/f4685252e5519cdfc0918f1398a51f19a11d7b10/.github/workflows/protocol.yml)

以上链接来自 WXSC 团队项目的历史记录。本仓库的 [host.yml](.github/workflows/host.yml) 在推送、PR 或手动触发时运行三组主机回归和 HIL 离线测试，[查看本仓库测试结果](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)。仓库仅收录精简源码、主机测试及脱敏摘要，未包含可烧录固件、私密网站、生产文件或设备凭据。
