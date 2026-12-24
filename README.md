# Open AG Patcher · Antigravity 2.42.0 Windows x64

适配并验证 Antigravity **2.42.0**。升级会覆盖已打补丁的语言服务器，需要重新应用补丁。

基于 [trustybird/AvenCores-open-antigravity-patcher](https://github.com/trustybird/AvenCores-open-antigravity-patcher) 的 Open AG Patcher 1.3.8 源码，以及 [marsoyang1/open-antigravity-patcher](https://github.com/marsoyang1/open-antigravity-patcher) 的 2.40.0 适配版本。原项目作者为 AvenCores，沿用 GPL-3.0 许可证，保留原项目署名。

## 原因与修复

各已验证版本的目标代码使用以下 token 栈槽：

| 版本 | 指令编码 | 指令 |
| --- | --- | --- |
| 2.40.0 | `48 8b 94 24 90 00 00 00` | `mov rdx,[rsp+0x90]` |
| 2.41.1 / 2.42.0 | `48 8b 94 24 88 00 00 00` | `mov rdx,[rsp+0x88]` |

2.42.0 沿用 2.41.1 的 `0x88` 编码，本次发布无需修改补丁逻辑。此前已同步更新未打补丁和已打补丁的 x64 签名，显式接受 `[\x88\x90]` 两种栈槽，
其余指令保持精确匹配。补丁写入的 6 字节、唯一性检查、备份恢复及失败处理保持原样，未使用固定文件偏移。

该修复识别上述已知指令编码，并不保证兼容未来版本。原项目其他补丁入口及其他架构未在本次更新中验证。

## 使用

从本仓库的 [最新 Release](https://github.com/marsoyang1/open-antigravity-patcher/releases/latest) 下载 Windows x64 EXE。

1. 完全退出 Antigravity。
2. 运行 `Open_AG_Patcher_Windows_x64_2.42.0_fixed.exe`，根据 Windows 提示授予权限。
3. 选择 **2 — Antigravity 2.0 patch**。
4. 完成后重新启动 Antigravity。

应用升级后若补丁被覆盖，请先退出应用，再运行工具选择 **2** 重新应用。若报签名不支持，请等待适配新版本。

恢复时退出 Antigravity，运行同一程序，选择 **6**。保留目标文件旁的 `.agybak` 备份。

## 验证范围

实际检测版本为 **2.42.0**，语言服务器大小为 **251691160 字节（240.0 MiB）**。
所有补丁及恢复操作均在临时副本中完成：

- 真实二进制副本初始为 `unpatched`，签名唯一。
- 补丁后为 `patched`，签名唯一；只写入 6 字节范围，实际 5 字节变化，大小及范围外字节不变。
- 恢复后为 `unpatched`，SHA-256 与原文件一致。
- 独立写入指定补丁字节的副本，无备份或补丁器元数据，仍能识别为 `patched`。
- `0x88` 和 `0x90` 两种编码的测试样本均通过补丁、识别和恢复测试。
- 缺失签名、同编码重复签名、跨两种编码重复签名及未支持的栈槽均拒绝写入。

2.40.0、2.41.1 的完整二进制曾在此前版本验证；本次完整二进制验证针对 2.42.0，旧编码通过样本做回归。
上述副本验证未修改实际安装文件。验证报告见 [validation.json](./validation.json)。
临时副本验证后，已在实际安装的 2.42.0 文件应用相同补丁，确认状态为 `patched` 并保留原文件备份；用户确认应用已恢复正常。新打包 EXE 的内嵌模块另行校验，尚未交互启动新 EXE。

## 构建与源码

源码包包含本次修复源码、GPL-3.0 许可证、构建依赖和验证脚本。在源码包根目录使用 Python 3.12：

```powershell
python -m venv .venv
& .venv/Scripts/python.exe -m pip install -r BUILD_REQUIREMENTS.txt
Set-Location source
& ../.venv/Scripts/python.exe -m PyInstaller --onefile --uac-admin --icon=icon.ico --name=Open_AG_Patcher_Windows_x64_2.42.0_fixed --noupx --clean --version-file=version.txt main.py
```

输出位于 `source/dist/`。修复差异见 `manager-gate-2.41.1.patch`。

测试脚本需传入未打补丁的真实二进制路径，只读输入文件，在脚本所在目录创建并清理临时副本：

```powershell
& .venv/Scripts/python.exe validate_manager.py 'C:\path\language_server.exe' --source source --report validation.json
```

## 许可证

GPL-3.0，完整条款见源码包中的 `LICENSE`。本项目为社区兼容性适配版本，与 Google 官方无关联。
