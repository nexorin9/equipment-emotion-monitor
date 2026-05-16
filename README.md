# 设备心情指数监控系统

医疗设备心情指数监控系统 — 用 EWMA 控制图对输液泵/监护仪/麻醉机时序数据建立正常波动基线，在设备即将进入异常状态前 N 分钟预测并推送预警，在护士站大屏展示「设备心情指数」和「即将报警」前驱信号。

## 核心功能

- **EWMA 控制图引擎**：建立设备正常波动基线，检测异常漂移
- **前驱特征检测**：在设备真正报警前发出预警
- **实时推送**：WebSocket 实时推送预警到护士站大屏和 CLI 工具
- **设备心情指数**：将 EWMA 漂移程度映射为 0-100 的心情指数

## 技术栈

- **Python**：核心引擎（数据适配、EWMA 基线、前驱检测、推送）
- **TypeScript/Node.js**：CLI 管理工具 + Web 可视化大屏

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+
- npm 或 yarn

### 安装

```bash
# 克隆项目
git clone <repo>
cd equipment-emotion-monitor

# Python 依赖
pip install -r requirements.txt

# Node.js 依赖
cd src/ts/cli && npm install
cd src/ts/web && npm install
```

### 启动

```bash
# 启动 Python 引擎
python src/python/core_engine/run_engine.py

# 启动 Web 大屏（另一个终端）
cd src/ts/web && npm start

# 使用 CLI 查看设备状态
cd src/ts/cli && npm start list
```

## 项目结构

```
equipment-emotion-monitor/
├── data/                    # 数据目录
├── templates/               # 模板目录
├── src/
│   ├── python/              # Python 核心引擎
│   │   ├── data_simulator/ # 设备时序数据模拟器
│   │   ├── data_adapter/   # 多源数据接入适配器
│   │   ├── ewma_engine/    # EWMA 控制图引擎
│   │   ├── precursor_detector/  # 前驱特征检测引擎
│   │   ├── push_server/    # WebSocket 推送服务器
│   │   └── core_engine/     # 核心引擎主程序
│   └── ts/                  # TypeScript/Node.js
│       ├── cli/             # CLI 管理工具
│       └── web/             # Web 可视化大屏
├── config/                  # 配置文件
├── scripts/                 # 脚本
├── tests/                   # 测试
└── docs/                    # 文档
```

## 配置

配置文件位于 `config/` 目录：

- `engine_config.yaml`：引擎配置
- `ewma_params.json`：EWMA 参数配置
- `data_sources.yaml`：数据源配置
- `websocket_server.yaml`：WebSocket 服务器配置

## CLI 命令

```bash
# 查看设备列表
npm start list

# 查看设备状态
npm start status <device_id>

# 查看预警列表
npm start alerts

# 配置管理
npm start config show
npm start config set <key> <value>
```

## Web 大屏

启动 Web 服务后访问：

- 仪表盘：`http://localhost:3000/dashboard`
- 预警中心：`http://localhost:3000/alerts`
- 设备详情：`http://localhost:3000/device/:id`

## 开发

```bash
# 运行测试
pytest tests/

# 运行 Python 测试
python -m pytest src/python/

# 代码检查
pylint src/python/
```

## License

MIT

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |