# PAGMS quick start

## Open the application

**[Download PAGMS.exe](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS.exe)** for Windows x64. Double-click it to open Dashboard with fictional data. Keep the launcher window open. Use **Switch to Empty Database** for a separate, persistent workspace. Reopening the EXE resumes the last workspace. **Exit PAGMS** stops the server.

For a backup, choose **Create backup...** and then **Create verified backup**. Use **Restore backup** in the launcher, select a snapshot and confirm to replace the active database. The previous copy is saved first. EXE data lives under `%LOCALAPPDATA%\PAGMS\data`, separate from any ZIP installation.

## ZIP alternatives

- **Portable Windows x64.** Extract the entire archive to a writable folder on a local NTFS drive. Open `Start_PAGMS.bat`. Choose D for the fictional demo or E for an empty database.
- **Source.** Install Python 3.13, run `Setup_PAGMS.bat` and select the database, then open `Start_PAGMS.bat`.
- The launcher prints the local URL after checking the app. Press Ctrl+C in the launcher window to stop it. If the port is occupied, use `Start_PAGMS.bat --port 5050` in a command prompt.

## Demonstrate the six modules

Open **Dashboard** for totals, **Artworks** for the catalogue and open batches, **Artists** for linked works, **Customers** for combined search and purchase history, **Transactions** for acquisitions and sales, and **Reports** for date-range analysis and CSV. In the demo, search Customers for `lane`, `visitor02` and `Australia`. Change the country to `Canada` to show the no-match state.

## Maintain ZIP data

**Local status & backups** displays the database path and creates a verified snapshot. To restore, stop PAGMS and run `Maintain_PAGMS.bat`. The menu also manages its own disposable demo database separately from the working database. Back up important work before making changes.

If startup reports a permissions problem, extract the complete archive to a writable local folder. Contact the school's IT staff if the institution blocks application execution.

---

## 中文速查

推荐[下载 PAGMS.exe](https://github.com/ngwddd/PAGMS/releases/download/v1.0.5/PAGMS.exe)，双击进入演示库。启动窗口可切换空库、备份及恢复数据。用 **Exit PAGMS** 停服。两个库分开保存，旧 ZIP 目录不受影响。

便携版解压后可直接打开 `Start_PAGMS.bat`，源码版先运行 Setup。首次选 D 装载演示库，或选 E 建空库。按 Ctrl+C 停止。页面底部的本地状态入口可查看数据库路径并备份。恢复前先停服，再运行 `Maintain_PAGMS.bat`。
