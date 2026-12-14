# Third-party notices

PAGMS.exe embeds the complete Portable Windows package. After first launch its notices and licence files are under `%LOCALAPPDATA%\PAGMS\app\1.0.5`.

The Portable Windows build bundles the official CPython 3.13.16 Windows x64 embeddable runtime. Its distribution licence is in `runtime/LICENSE.txt`. The archive also contains the runtime support files supplied by that upstream distribution.

The pinned Python dependencies are listed in `requirements.txt`. Their included licence texts and notices are retained under the corresponding `runtime/packages/*.dist-info` directories in the portable package. The manifest records the verified CPython archive hash, dependency wheel hashes and packaged file hashes.

[Python distribution](https://www.python.org/downloads/release/python-31316/) · [Python licensing](https://docs.python.org/3.13/license.html) · [Dependency list](requirements.txt)

---

## 中文说明

PAGMS.exe 内含完整便携包，首次启动后可在 `%LOCALAPPDATA%\PAGMS\app\1.0.5` 查阅许可文件。

Windows x64 便携包保留了 CPython 官方嵌入式运行时的许可，以及各个依赖在 `dist-info` 中的许可文件。随包清单记录运行时校验值和依赖轮子包的校验值。
