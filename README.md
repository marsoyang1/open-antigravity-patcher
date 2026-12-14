# Open AG Patcher · Antigravity 2.40.0 适配版

基于 Open AG Patcher 1.3.8 的 Windows x64 兼容性修复，解决 Antigravity **2.40.0** 的 `language_server.exe` 无法匹配补丁签名的问题。

## 项目来源

本项目基于 [trustybird/AvenCores-open-antigravity-patcher](https://github.com/trustybird/AvenCores-open-antigravity-patcher) 提供的源码进行修改与打包。原项目作者为 **AvenCores**，感谢原作者及源码镜像维护者。

源码基线提交：[`b59258f`](https://github.com/trustybird/AvenCores-open-antigravity-patcher/commit/b59258fbc2f4c397e3b752c5a9033b5185bd9641)。本仓库为社区适配版本，与 Google 官方无关联。

## 修复内容

原版在 Antigravity 2.40.0 上可能提示：

```text
gate signature not found (unsupported version?)
```

原因是该版本 x64 二进制中的栈读取指令改用了 `disp32` 编码，原有签名仍匹配旧的短位移编码。

本次修改位于 `source/patcher/manager/patcher.py`，仅更新 `MANAGER_GATE_X64` 的两条正则表达式：

- 适配 2.40.0 的未打补丁签名。
- 同步适配已打补丁签名，避免已打补丁的文件显示为 `unknown`。
- 沿用原有的唯一性检查、失败保护及备份恢复逻辑，不使用固定文件偏移。

## 适用范围

| 项目 | 已验证范围 |
| --- | --- |
| 系统与架构 | Windows x64 |
| Antigravity 版本 | 2.40.0 |
| 补丁目标 | `resources/bin/language_server.exe` |
| 源码基线版本 | Open AG Patcher 1.3.8 |

本次 x64 签名为针对上述编码的替换，旧版短位移编码不在此签名的识别范围内。其他版本、架构和原项目的其他补丁入口未在本次适配中验证。

## 下载与使用

在本仓库的 [Releases 页面](https://github.com/marsoyang1/open-antigravity-patcher/releases/latest)下载：

```text
Open_AG_Patcher_Windows_x64_2.40_fixed.exe
```

1. 完全退出 Antigravity。
2. 运行补丁程序，按 Windows 提示授予所需权限。
3. 选择 **`2` — Antigravity 2.0 patch**，应用语言服务器补丁。
4. 看到完成提示后，重新启动 Antigravity。

需要恢复时，退出 Antigravity，运行同一程序，选择 **`6` — Antigravity 2.0 restore**。

程序会在目标文件旁创建 `.agybak` 备份，恢复依赖该备份，请妥善保留。Antigravity 更新后，应先确认新版本兼容性。

## 验证结果

使用 Antigravity 2.40.0 的真实二进制副本验证，所有写入操作均在临时副本完成：

- 初始状态为 `unpatched`，未打补丁签名唯一。
- 应用补丁后为 `patched`，已打补丁签名唯一。
- 写入范围为 6 字节，文件大小与范围外字节保持一致。其中实际有 5 字节变化，第 3 字节前后均为 `08`。
- 从备份恢复后为 `unpatched`，SHA-256 与原文件一致。
- 独立写入相同补丁字节、不附带本补丁器备份的二进制副本，也可识别为 `patched`。
- 缺失签名或存在重复未打补丁签名时，拒绝写入。
- 从打包 EXE 中加载编译后的 manager 模块，核对两条签名及真实二进制状态，通过。

尚未交互启动需要 UAC 的交付 EXE；上述验证覆盖源码流程与打包模块。未验证由其他工具修改后的实际安装文件，以独立打补丁副本验证对应识别路径。

详细结果见 [validation.json](./validation.json)，发布附件也提供相同报告。

## 源码与构建

对应修复源码随 Release 一同提供：

```text
Open_AG_Patcher_2.40_fixed_source.zip
```

本仓库及源码包包含修复源码、许可证、构建依赖清单和验证脚本。在仓库或解压后的源码包根目录，使用 Python 3.12 执行：

```powershell
python -m venv .venv
& .venv/Scripts/python.exe -m pip install -r BUILD_REQUIREMENTS.txt
Set-Location source
& ../.venv/Scripts/python.exe -m PyInstaller --onefile --uac-admin --icon=icon.ico --name=Open_AG_Patcher_Windows_x64_2.40_fixed --noupx --clean --version-file=version.txt main.py
```

生成文件位于 `source/dist/`。发布附件 `manager-gate-2.40.patch` 提供本次修改的独立差异文件，`SHA256SUMS.txt` 提供文件校验值。

## 许可证

沿用原项目的 **GPL-3.0** 许可证，详见 [LICENSE](./LICENSE)。原项目的版权与署名予以保留，本次适配的对应源码随发布包提供。
