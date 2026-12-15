# Open AG Patcher · Antigravity 2.41.1 / 2.40.0 编码适配

本次更新解决 Antigravity 升级到 **2.41.1** 后再次出现的：

```text
gate signature not found (unsupported version?)
```

基于 [trustybird/AvenCores-open-antigravity-patcher](https://github.com/trustybird/AvenCores-open-antigravity-patcher) 的 Open AG Patcher 1.3.8 源码，以及 [marsoyang1/open-antigravity-patcher](https://github.com/marsoyang1/open-antigravity-patcher) 的 2.40.0 适配版本。原项目作者为 AvenCores，沿用 GPL-3.0 许可证，保留原项目署名。

## 原因与修复

2.40.0 与 2.41.1 的目标代码中，token 栈槽不同：

| 版本 | 指令编码 | 指令 |
| --- | --- | --- |
| 2.40.0 | `48 8b 94 24 90 00 00 00` | `mov rdx,[rsp+0x90]` |
| 2.41.1 | `48 8b 94 24 88 00 00 00` | `mov rdx,[rsp+0x88]` |

上一版签名精确匹配 `0x90`，因此无法识别新版本的 `0x88`。
本次同时更新未打补丁和已打补丁的 x64 签名，显式接受 `[\x88\x90]` 两种栈槽，
其余指令保持精确匹配。补丁写入的 6 字节、唯一性检查、备份恢复及失败处理保持原样，未使用固定文件偏移。

该修复识别上述已知指令编码，并不保证兼容未来版本。原项目其他补丁入口及其他架构未在本次更新中验证。

## 使用

从本仓库的 [最新 Release](https://github.com/marsoyang1/open-antigravity-patcher/releases/latest) 下载 Windows x64 EXE。

1. 完全退出 Antigravity。
2. 运行 `Open_AG_Patcher_Windows_x64_2.41.1_fixed.exe`，根据 Windows 提示授予权限。
3. 选择 **2 — Antigravity 2.0 patch**。
4. 完成后重新启动 Antigravity。

恢复时退出 Antigravity，运行同一程序，选择 **6**。保留目标文件旁的 `.agybak` 备份。

## 验证范围

实际检测版本为 **2.41.1**，语言服务器大小为 **239346328 字节（228.3 MiB）**。
所有补丁及恢复操作均在临时副本中完成：

- 真实二进制副本初始为 `unpatched`，签名唯一。
- 补丁后为 `patched`，签名唯一；只写入 6 字节范围，实际 5 字节变化，大小及范围外字节不变。
- 恢复后为 `unpatched`，SHA-256 与原文件一致。
- 独立写入指定补丁字节的副本，无备份或补丁器元数据，仍能识别为 `patched`。
- `0x88` 和 `0x90` 两种编码的测试样本均通过补丁、识别和恢复测试。
- 缺失签名、同编码重复签名、跨两种编码重复签名及未支持的栈槽均拒绝写入。

2.40.0 的完整二进制曾在上一版适配中验证；本次只用 `0x90` 编码样本做兼容性回归，未重新验证完整 2.40.0 二进制。
上述自动验证未修改实际安装文件。验证报告见 [validation.json](./validation.json)。
交付 EXE 的内嵌编译模块已校验；用户随后手动实测新版程序成功，实测后只读检查实际安装的 2.41.1 文件，状态为 `patched`。

## 构建与源码

源码包包含本次修复源码、GPL-3.0 许可证、构建依赖和验证脚本。在源码包根目录使用 Python 3.12：

```powershell
python -m venv .venv
& .venv/Scripts/python.exe -m pip install -r BUILD_REQUIREMENTS.txt
Set-Location source
& ../.venv/Scripts/python.exe -m PyInstaller --onefile --uac-admin --icon=icon.ico --name=Open_AG_Patcher_Windows_x64_2.41.1_fixed --noupx --clean --version-file=version.txt main.py
```

输出位于 `source/dist/`。修复差异见 `manager-gate-2.41.1.patch`。

测试脚本需传入未打补丁的真实二进制路径，只读输入文件，在脚本所在目录创建并清理临时副本：

```powershell
& .venv/Scripts/python.exe validate_manager.py 'C:\path\language_server.exe' --source source --report validation.json
```

## 许可证

GPL-3.0，完整条款见源码包中的 `LICENSE`。本项目为社区兼容性适配版本，与 Google 官方无关联。
