# AI Embedded Workflow

[![Host regression](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml/badge.svg?branch=main)](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)

**从一次 ADC 移位错误，到一张碰触后打开网页的 NFC 卡。** 三个独立项目展示同一个工程问题：AI 参与开发后，怎样证明改动符合预期？

[快速复现](#快速复现) · [Agent 工作流](docs/workflow.md) · [验证记录](docs/evidence.md) · [Actions 配置](.github/workflows/host.yml) · [历史 PR](https://github.com/cyx7675/WXSC/pull/1)

| 项目 | 关键问题 | 可运行的测试 | 实物验证边界 |
|---|---|---|---|
| [CRT-WXSC](samples/stm32) · STM32 / FreeRTOS | 一个移位错误会破坏哪些数据？ | [协议回归](samples/stm32/tests/protocol.c) · [注入错误](tests/mutation.py) | 独立 ST-LINK 采样记录，未覆盖串口线路质量 |
| [i.MX6ULL](samples/ota) · Linux A/B OTA | 尝试次数用完后，调用方会看到什么？ | [内存状态机](tests/ota.c) | 未操作分区、看门狗或真实启动程序 |
| [CloudTap](samples/nfc) · NFC × Web | 同一网址能否只消费一次，又允许再次碰卡？ | [入口与历史记录](tests/nfc.cjs) | R3 设计检查有记录，射频、点灯与手机联调待测 |

## CRT-WXSC 团队分工

[WXSC](https://github.com/cyx7675/WXSC) 是我们共同开发的项目。本仓库由 LJR3333 维护，选取下位机的协议处理、故障注入和自动化回归作为展示案例。

| 成员 | 负责内容 |
|---|---|
| [LJR3333](https://github.com/LJR3333) | STM32 下位机固件开发，包括 FreeRTOS 任务、传感器采集和通信 |
| [cyx7675](https://github.com/cyx7675) | 上位机开发，将上位机与下位机代码整合到 WXSC 项目仓库 |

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

以上链接来自 WXSC 团队项目的历史记录。本仓库的 [host.yml](.github/workflows/host.yml) 在推送、PR 或手动触发时分三组运行，[查看本仓库三组测试结果](https://github.com/LJR3333/AI-Embedded-Workflow/actions/workflows/host.yml)。仓库仅收录精简源码、主机测试及脱敏摘要，未包含可烧录固件、私密网站、生产文件或设备凭据。
