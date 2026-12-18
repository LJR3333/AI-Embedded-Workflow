# 从克隆到第一次回归

[首页](../README.md) · [任务卡](../templates/tasks.md) · [工程规范](../AGENTS.md)

主机练习无需开发板、密钥、Keil 或 AI 订阅。参考环境为 Python 3.12、Node.js 24 和主机编译器。脚本使用 Python 标准库，支持 Python 3.10+。只做 STM32 或 OTA 可省略 Node.js，只做 NFC 可省略 C 编译器。

## 1. 安装工具

**Windows**　安装 Git for Windows、Python 3.12（启用 PATH）、Node.js 24 和 Visual Studio Build Tools 的「使用 C++ 的桌面开发」工作负载，包含 MSVC 与 Windows SDK。打开 Developer PowerShell，检查下列命令能否找到工具。

```powershell
git --version
python --version
node --version
Get-Command cl
```

**Ubuntu 24.04**　以下命令在 Ubuntu 主机或虚拟机运行。用发行版包安装 Git、Python 和编译器。另用 Node.js 官方 24.x Linux 二进制包，按主机架构选择文件，解压后将 bin 加入 PATH。已有可用 Node.js 时先检查版本。

```sh
sudo apt update
sudo apt install git python3 build-essential
python3 --version
cc --version
node --version
```

可从 [Git](https://git-scm.com/downloads)、[Python](https://www.python.org/downloads/)、[Node.js 24](https://nodejs.org/dist/latest-v24.x/) 和 [Visual Studio](https://visualstudio.microsoft.com/downloads/) 获取安装文件。

## 2. 获取仓库

两种环境都可以使用 Git。已有仓库则直接进入根目录。ZIP 用户解压后确认保留隐藏目录 .agents，并进入含 check.py 的目录。

```sh
git clone https://github.com/LJR3333/AI-Embedded-Workflow.git
cd AI-Embedded-Workflow
```

## 3. 先跑环境检查，再跑测试

Windows Developer PowerShell

```powershell
python tools/doctor.py
.\start.cmd
$LASTEXITCODE
```

Ubuntu 终端

```sh
python3 tools/doctor.py
sh check.sh
echo $?
```

环境检查只读取文件、定位编译器和查询 Node 版本。退出 0 代表检查通过，1 表示文件或本地链接异常，2 表示工具缺失或参数有误。它不编译代码，也不能验证 Agent 是否已加载 Skill。两条命令可各自追加同一参数，例如 `python3 tools/doctor.py nfc` 和 `sh check.sh nfc`。

| 参数 | 运行内容 | 预期末行 |
|---|---|---|
| stm32 | 主机编译 C 样例，再对临时副本注入移位错误 | PASS stm32 |
| ota | 模拟读写和启动槽状态，输出回退时的 rc=-1 | PASS ota |
| nfc | 用 Node 模拟网址消费 | PASS nfc |

全量测试依次输出三组 PASS 且最终退出 0。出现错误时停在第一组失败处。Windows 入口优先使用已存在的 Codex 缓存 Python，再查 PATH。需确保使用同一解释器时直接运行 `python -B check.py`。Windows 以 MSVC C++ 模式编译，Ubuntu 使用 C99。两者均不代表 Keil 或板上结果。

## 4. 让 Agent 使用 Skill

在支持仓库 Skill 的 Codex 客户端中打开仓库根目录，新建会话，输入 `$` 检查是否有下列名称。仓库的 [.agents/skills](../.agents/skills) 已包含四个独立目录，不需要覆盖个人全局配置。可按任务描述自然语言请求，也可显式点名。

```text
用 $embedded-host-regression 验证 STM32 的 ADC 故障注入。只做主机验证，报告命令、退出码和证据。
```

如果列表未更新，核对打开的目录和隐藏文件，重启客户端。仍不可用时，直接要求 Agent 阅读 `.agents/skills/embedded-host-regression/SKILL.md` 并执行任务卡 02。手动读取可验证工作流程，不能证明自动发现成功。

迁移到其他工程时，先审查目标项目的构建和下载钩子。只复制需要的完整 Skill 子目录到目标仓库的 .agents/skills 下，遇到同名目录先比较。把示例入口改成目标仓库的已验证命令，重新填写 [Profile](../templates/profile.md)，保留原项目约束。若需撤销，只移除本轮新增目录。

## 5. 常见阻塞

| 现象 | 最小检查动作 |
|---|---|
| 找不到 cl | 打开 Developer PowerShell 并检查 C++ 工作负载 |
| 找不到 cc | 在 Ubuntu 安装 build-essential，再运行 cc --version |
| 找不到 node | 确认 Node 的 bin 已加入 PATH，重新打开终端 |
| 反例测试失败 | 先看正常用例是否编译成功，再查具体断言，不能将任意非零退出视作命中 |
| 需要硬件结论 | 根据 [工程规范](../AGENTS.md) 核对目标、授权、镜像和仪器，另行安排板上验证 |
