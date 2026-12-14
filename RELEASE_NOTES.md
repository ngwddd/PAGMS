# PAGMS v1.0.5 — Windows Launcher Update

**[Download PAGMS.exe for Windows x64](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS.exe)**

Double-click **PAGMS.exe**. The first launch prepares a local runtime, creates a fictional demo and opens Dashboard in your default browser. Keep the small PAGMS window open while you work. Use **Exit PAGMS** to stop the service. No Python installation, administrator access, desktop shortcut or manual extraction is required on a standard Windows 10/11 x64 system with .NET Framework 4.8.

- **Open Dashboard** reopens the verified local service. Double-clicking the EXE again does the same.
- **Switch to Empty Database** opens a separate workspace. Save edits before switching. Both workspaces retain their own records. Subsequent launches reopen the last workspace.
- **Create backup...** opens the status page. Select **Create verified backup**. To restore, use **Restore backup** in the launcher, choose a snapshot and select **Confirm restore**. The launcher stops the service and saves the previous database before replacement.
- Keep your data in `%LOCALAPPDATA%\PAGMS\data`. The program cache is separate. The EXE does not import databases from older ZIP folders.

## Other downloads

- [Portable Windows x64 ZIP](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS_v1.0.5_Portable_Windows.zip) — extract the whole folder and run `Start_PAGMS.bat`.
- [Source ZIP](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS_v1.0.5_Source.zip) — Python 3.13 and first-time setup required.
- [SHA-256 checksums](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS_v1.0.5_SHA256SUMS.txt) — compare with `Get-FileHash .\PAGMS.exe -Algorithm SHA256`.

The EXE is unsigned. SmartScreen or school policy may restrict it. Follow device policy and ask school IT about an approved option. Keep protections enabled.

The [v1.0.4 assessment baseline](https://github.com/ngwddd/PAGMS/releases/tag/v1.0.4) remains available. Business rules, SQL, schema and demo data are unchanged. Automated Windows tests cover the EXE, browser workflow, both ZIPs, 53 regression tests and 11 calculation checks. School device approval, a team member's independent trial and the owner's final sign-off are separate from these tests.

---

## 中文发布说明

**[下载 PAGMS.exe（Windows x64）](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS.exe)**，双击即可进入演示库。程序自动准备运行环境并打开浏览器，无需安装 Python、手动解压或创建桌面快捷方式。

启动窗口可切换独立空库，重新打开时保留上次选择和数据。点击 **Create backup...** 后在页面选择 **Create verified backup**。恢复时在启动窗口点 **Restore backup**，选好快照后点 **Confirm restore**。关闭浏览器不会停服，请用 **Exit PAGMS** 退出。

数据库保存在 `%LOCALAPPDATA%\PAGMS\data`，旧 ZIP 的数据不会自动迁移。EXE 未签名，请遵守学校设备策略，保留安全防护。上方提供便携 ZIP、源码和校验值。v1.0.4 仍是考核基线，学校设备、组员独立试用及项目负责人验收需另行确认。
