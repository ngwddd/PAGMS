# PAGMS quick start

## Open the application

- **Portable Windows x64.** Extract the entire archive to a writable folder on a local NTFS drive. Open `Start_PAGMS.bat`. Choose D for the fictional demo or E for an empty database.
- **Source.** Install Python 3.13, run `Setup_PAGMS.bat` and select the database, then open `Start_PAGMS.bat`.
- The launcher prints the local URL after checking the app. Press Ctrl+C in the launcher window to stop it. If the port is occupied, use `Start_PAGMS.bat --port 5050` in a command prompt.

## Demonstrate the six modules

Open **Dashboard** for totals, **Artworks** for the catalogue and open batches, **Artists** for linked works, **Customers** for combined search and purchase history, **Transactions** for acquisitions and sales, and **Reports** for date-range analysis and CSV. In the demo, search Customers for `lane`, `visitor02` and `Australia`. Change the country to `Canada` to show the no-match state.

## Maintain data

**Local status & backups** displays the database path and creates a verified snapshot. To restore, stop PAGMS and run `Maintain_PAGMS.bat`. The menu also manages its own disposable demo database separately from the working database. Back up important work before making changes.

If startup reports a permissions problem, extract the complete archive to a writable local folder. Contact the school's IT staff if the institution blocks application execution.

---

## 中文速查

便携版解压后可直接打开 `Start_PAGMS.bat`，源码版先运行 Setup。首次选 D 装载演示库，或选 E 建空库。按 Ctrl+C 停止。页面底部的本地状态入口可查看数据库路径并备份。恢复前先停服，再运行 `Maintain_PAGMS.bat`。
