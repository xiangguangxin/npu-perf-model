# OpenNPU 参考架构与后续 ESL 建模计划

## 1. 上游与版本基线

- 上游：[openasic-org/OpenNPU](https://github.com/openasic-org/OpenNPU)
- 开发团队：复旦大学 VIPLAB 与 StarSilicon
- 上游许可：Apache-2.0；具体文件及第三方材料仍遵循其原有许可声明。
- 固定版本：[v1.1.0](https://github.com/openasic-org/OpenNPU/releases/tag/v1.1.0)
- Git commit：[`196a3e21384b4ce850d587cfe21f9f38de9f479c`](https://github.com/openasic-org/OpenNPU/commit/196a3e21384b4ce850d587cfe21f9f38de9f479c)
- 子模块：`third_party/opennpu/`。保持上游独立，不修改其 RTL，不把模型权重或 FPGA 构建产物复制到本仓库。

本次仅建立参考源码入口和研究计划，不代表已经构建、运行或完成 SystemC 建模。现有 GEMM/TLM 性能模型与独立 2×2 PE、RR 仲裁器对拍测试继续保留。

## 2. 获取参考源码

在已有的 npu-perf-model 工作目录执行：

```bash
git pull
git submodule update --init --recursive third_party/opennpu
git -C third_party/opennpu rev-parse HEAD
```

新克隆也可以使用 `git clone --recurse-submodules https://github.com/xiangguangxin/npu-perf-model.git`。应确认 HEAD 为上述固定 commit。更新上游时单独提交子模块指针并重新验证基线。

## 3. 阅读入口

| 路径（相对子模块） | 研究对象 |
| --- | --- |
| `docs/` | 架构、指令格式、编译与仿真文档 |
| `rtl/` | 140/280 MHz 基线 RTL，优先研究 |
| `rtl_160m/` | 160/320 MHz 高频变体，后续另行比较 |
| `rtl/pe/` | PE 计算、数据与控制流水线 |
| `rtl/vpu/` | 向量、归约和激活相关单元 |
| `rtl/sim/` | Verilator 仿真入口 |
| `python/opennpu/` | 编译、指令生成与验证 |
| `runtime/` | C11 运行时、HAL 与驱动 |
| `examples/`、`tests/` | 可复现负载与测试 |

首先理解指令如何驱动 DMA、PE 和 VPU，以及各单元间数据依赖与并行关系；实际微架构、握手、精度和时钟口径以固定版本源码为准。

## 4. 分阶段开发（均未实现）

| 阶段 | 目标 | 验收标准 |
| --- | --- | --- |
| ONPU-0 | 复现上游 RTL 仿真 | 固定版本、工具版本、命令、测试日志与结果可追溯 |
| ONPU-1 | RTL 架构与接口梳理 | 模块图、ISA、时钟域、寄存器、数据流及握手文档 |
| ONPU-2 | PE 功能与周期精确模型 | 选定单元，在同一输入和复位条件下比较数值、valid/ready 管脚及输出周期 |
| ONPU-3 | DMA / SRAM / VPU 建模 | 独立事务、竞争、流水线、背压及并发场景对拍 |
| ONPU-4 | NPU 指令级 SystemC 集成 | 运行相同指令与输入，逐指令对齐完成周期和结果；定位首个差异 |
| ONPU-5 | TLM 性能模型与校准 | 对比 RTL 的延迟、吞吐、访存量、单元利用率，明确误差和适用范围 |
| ONPU-6 | gem5 + SystemC 集成 | CPU 通过 MMIO 配置 NPU，DMA 访问模拟主存，验证时钟与事件同步 |

## 5. 建模与验证原则

- 将上游 Verilator RTL 作为固定版本参考，不把现有近似 TLM 模型当作 cycle-accurate 实现。
- 功能参考与时序参考分开：数值、事务顺序、握手周期分别验证；不要通过对比总耗时推断逐周期一致。
- 定义采样沿、复位、跨时钟域、背压、时钟单位与事件标识；保留首个差异和原始 trace。
- 先做单模块，再做指令与系统集成。后续模型与测试放在本仓库自身的目录。
- 不默认将上游编译器、运行时或 FPGA 工具链加入现有 CMake 构建。

上游资料：[README](https://github.com/openasic-org/OpenNPU/blob/196a3e21384b4ce850d587cfe21f9f38de9f479c/README.md)。
