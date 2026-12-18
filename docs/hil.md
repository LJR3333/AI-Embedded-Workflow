# CRT-WXSC · V2.0 被动 HIL 验证

[首页](../README.md) · [脚本](../hil/run.py) · [断言](../hil/verify.py) · [离线测试](../hil/test_hil.py)

目标是同时核对运行中固件的发送计数与 USART2 实际输出。当前版本只做观察，不发控制命令，不提供烧录、复位、断点、写内存或电源控制入口。主动传感器激励与闭环控制暂未覆盖。

## 1. 无板演练

在仓库根目录使用 Python 3.10+。以下命令适用于 Windows PowerShell，Linux 将 python 换成 python3。仿真与历史回放只需要标准库。

```powershell
python -B hil/test_hil.py
python -B hil/run.py simulate
```

第一条用模拟时钟、分块串口、内存计数和故障输入测试采集与判定。第二条使用一秒合成数据，生成三类各 10 帧、共 720 字节和 6 个快照。预期 simulate PASS，hardware NOT_RUN。CI 只运行这两条命令，不能证明设备已连接。

每次运行在 private/hil/ 下创建独立目录。report.json 包含模式、实际命令、时间、返回码、文件 SHA-256、阶段统计和异常。report.md 用于快速阅读。配置、原始数据和报告仅留本地，不上传。

| 退出码 | 含义 | 下一步 |
|---|---|---|
| 0 PASS | 当前模式满足其判据 | 先看 mode 和 hardware，再引用结果 |
| 1 FAIL | 数据违反断言 | 保留本轮记录，先查第一项异常 |
| 2 BLOCKED | 工具、文件、设备或授权条件不满足，或参数错误 | 核实缺项，不自动重置设备 |

## 2. 回放已有证据

```powershell
python -B hil/run.py replay --ram private/ram.jsonl
python -B hil/run.py replay --uart private/uart.bin
```

按实际位置替换路径。RAM 使用历史 observe_rtos 格式或本工具 live 产生的 ram.jsonl，需包含一条装载段一致记录和连续的 i、c 快照。UART 文件是原始二进制字节流，不能用文本日志或异步 RAM 包代替。分开提供的两份文件不能证明时间窗同步，即使同时指定也仅逐项判断。

历史验证用 59.997 秒与 61.012 秒两轮独立记录复测。前者仅时长断言失败，后者有 306 点和 305 个连续区间。历史数据与固件不随仓库分发。

## 3. 只枚举和预检

仅设备模式需要 [依赖](../hil/requirements.txt)。先在项目根目录建立隔离环境。已准备本地配置时跳过复制步骤。

```powershell
python -m venv private/venv
.\private\venv\Scripts\python.exe -m pip install -r hil/requirements.txt
.\private\venv\Scripts\python.exe hil/run.py list
Copy-Item hil/config.example.json private/crt.json -Confirm
.\private\venv\Scripts\python.exe hil/run.py preflight --config private/crt.json
```

Ubuntu 使用 python3 创建环境，解释器为 private/venv/bin/python，复制用 cp -n。list 仅列可用串口和探针序列号摘要，preflight 解析本地 AXF 和设备清单，两者都不进入 SWD 会话或打开业务串口。预检通过后仍需核对板上镜像。

| 配置 | 填写依据 |
|---|---|
| board | 实际板号或可追溯的工位标识 |
| probe | list 输出中经确认的唯一探针摘要 |
| port | 已确认接入该板 USART2 TX 的串口，不根据端口顺序猜测 |
| baud | 当前 CRT-WXSC 正常遥测为 115200、8N1，启动配置阶段不在验收窗口 |
| axf、sha256 | 已审核基线 AXF 的路径与独立留存的文件哈希。Windows JSON 路径可用正斜线 |
| rx_only | 逐项确认接线后才设为 true |

**接线检查**　依据本板原理图确认电平和共地。USB 串口只接接收端与地，板端 TX 接适配器 RX。断开适配器 TX、供电、DTR、RTS 与复位或启动控制线，避免开端口时的电平跳变。ST-LINK 使用板卡已验证的 SWD 调试接线，确认没有其他调试会话占用。不得将未经确认的模块或串口直接接入。

## 4. 单独授权后的真机观察

仅在设备确认、预检通过且已获准接板时运行。使用现有固件，先让板卡进入正常遥测阶段。

```powershell
.\private\venv\Scripts\python.exe hil/run.py live --config private/crt.json --confirm-read-only
```

适配器限定当前工程单装载段 AXF 和 18 个 32 位符号。先校验本地 AXF 哈希、探针、器件标识及板上装载段逐字节一致性，随后启用串口接收，清空主机积压，按约 200 ms 周期读取计数，观察 61 秒。保存 uart.bin、ram.jsonl 和判定报告。禁止用其他变体直接替换。调试接口可能改变总线负载。配置中的板号和串口物理归属由操作者确认，软件无法独立证明。

- **RTOS**　沿用历史基线，双时基均至少 60000 tick，间隔大于 0 且小于 400 tick，调度器运行，任务数为 10。CAN、IMU、导航、GPS 和发送计数逐段推进，指定错误计数不增长。缺传感器时先核对台架输入。
- **串口**　依据 CRT-WXSC 的 task_tx_pack.c 和 app_types.h。帧头 55 AA，类型 0/1/2 对应 ADC/NAV/MOTOR，总长 27/22/23 字节。各类序号独立按 256 回绕。CRC16/MODBUS 覆盖末四字节之前的数据，低字节在前，帧尾 AA 55。持续流允许首尾半帧，首段不足 27 字节无法鉴别的噪声也可能被忽略；内部杂字节、校验错误、缺类或序号异常失败。
- **双通道**　同一窗口比较每类有效帧数和发送计数增量，暂用 3 帧或 3% 中较大者作为边界容差，需实测收敛。NAV 和 MOTOR 计数在发送前递增，ADC 计数反映 DMA 启动成功。差值仅作定位线索。该判据不证明载荷精度或零丢帧。

失败时留存原始数据，停止新增动作。只需关闭本轮会话，无固件回退。若串口异常，先独立回放 uart.bin；若镜像不匹配，核对已存档 AXF，禁止以重新烧录消除差异。
