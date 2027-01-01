# 《王国保卫战》超宽屏补丁｜Kingdom Rush Ultrawide

[English](README.en.md) · Windows x64 · Steam · 非官方补丁

《王国保卫战》五部曲的**分辨率适配补丁**，支持宽屏、超宽屏和无边框全屏。初代、前线、起源和联盟还可自定义窗口分辨率。**宽屏适配**和**手柄操作**可以单独安装，也能一起使用。安装后从 Steam 原入口启动，无需常驻映射程序。

**[下载 Windows x64 独立安装器](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/releases/latest/download/Kingdom-Rush-Ultrawide-Setup.exe)** · [发布说明与 SHA-256](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/releases/latest)

双击一个 EXE 即可完成安装、切换和还原。无需安装 Python、编译器或额外插件。《复仇》的手柄模块已随安装器提供。

| 功能 | 初代、前线、起源 | 复仇 | 联盟 |
| --- | --- | --- | --- |
| 桌面无边框全屏、菜单和加载背景铺满 | ✓ | ✓ | ✓ |
| 战斗与世界地图 | 上下平移、滚轮缩放 | 原生镜头，扩展宽高比 | 上下平移、滚轮缩放 |
| 自定义窗口分辨率 | ✓ | 使用游戏原有选项 | ✓ |
| 手柄选塔、建塔菜单和 PS / Xbox 动态提示 | ✓ | ✓ | ✓ |
| 技能瞄准时按 R3 吸附道路 | ✓ | 保留原生瞄准 | ✓ |

宽屏模式按比例放大背景，可能看不到部分上下装饰。战斗中可通过移动镜头查看其他位置。剧情漫画保留原版布局和黑边。《传奇》不在支持范围内。

## 图形安装器

![独立安装器示例，五款游戏可分别设置两项功能](docs/installer-zh.jpg)

1. 关闭游戏，下载并运行 `Kingdom-Rush-Ultrawide-Setup.exe`。右上角可切换简体中文和 English。首次检测会读取游戏文件，请等待校验完成。
2. 安装器自动读取 Steam 游戏库。未找到游戏或发现多个副本时，点「选择游戏库」指定对应的 Steam 库或 `steamapps/common`。点击游戏名下方的路径可查看完整位置。
3. 每行会显示已安装的功能。分别勾选想保留的「宽屏」和「手柄」，也可用表头整列勾选。只会写入有变化的游戏。点击「应用更改」，核对列表后确认。
4. 等待校验完成，从 Steam 正常启动。要还原某款，取消该行两项勾选并应用。要还原全部可用游戏，点「全部还原」后再应用。选择「更多设置」可设置自定义窗口尺寸。

首次安装在游戏程序旁创建 `.krultra.bak`，请保留。游戏库须可写并支持硬链接，例如 NTFS。建议为每款首次安装的游戏预留其 EXE 两倍大小的可用空间。安装器不修改存档，未知版本会禁用勾选。旧版用户可把名为 `游戏名.exe.bak` 的原版备份放在安装器旁的 `Originals` 文件夹，也可在「更多设置」中手动指定。只接受哈希匹配的原版文件。

安装器未做代码签名。请从本仓库的 Releases 页面下载并核对 SHA-256。已下载独立 EXE 的用户可以跳过下方源码步骤。

## 从源码运行（可选）

1. 关闭游戏。准备 **Windows 版 Python 3.13 x64**，确保终端能运行 `python --version`。安装器最低要求 Python 3.11。
2. 下载[仓库 ZIP](https://github.com/Cotorsky/Kingdom-Rush-Ultrawide/archive/refs/heads/main.zip)，完整解压到独立目录。保留所有文件和子目录。
3. 如果要给**复仇安装手柄功能**，先在解压目录打开终端，执行下面的命令。其他游戏和仅宽屏模式不需要额外依赖。

```powershell
python -m pip install -r requirements-vengeance.txt
```

4. 双击 `setup.cmd`，选择游戏，再选择功能。建议先选 **1** 检查版本。**2** 仅宽屏，**3** 仅手柄，**4** 两者同时启用，**5** 还原。第一次安装会在游戏 EXE 旁生成 `.krultra.bak` 备份，请保留。

**安装器会修改选中的游戏 EXE。** 它检查原始文件和生成结果的 SHA-256，不写入存档。切换功能时从原版重新生成，选择“仅手柄”会移除之前的宽屏改动。运行时游戏自身仍会读写设置和存档。

## 命令行

```powershell
python patch.py status
python patch.py install --game classic --ultrawide
python patch.py install --game origins --controller
python patch.py install --game frontiers --game alliance --ultrawide --controller
python patch.py window 1536x648
python patch.py window reset
python patch.py restore --game origins
```

不指定 `--game` 时会处理检测到的全部支持游戏。可重复指定游戏。若自动检测不到或存在多个副本，添加 `--common "E:\SteamLibrary\steamapps\common"`。自定义尺寸为四款 LÖVE 游戏共用，写入 `%LOCALAPPDATA%\KR-Trilogy-Window.txt`，重启并取消全屏后在列表里选取。最小 640×480，比例 4:3 到 32:9，尺寸须适合当前桌面。

## 操作

- 勾选游戏的全屏选项使用当前桌面尺寸。前三代和联盟在超宽屏战斗中将鼠标移到上下边缘中段即可平移。向下滚动查看全图，向上滚动放大。
- 手柄按 **R3** 就近选塔，按 **× / A** 打开圆盘，左摇杆指向图标，再按确认。**○ / B** 取消。按住 **L3** 精细移动。方向键左、上、右对应技能，**□ / X** 提前出兵。
- 前三代和联盟按 **CREATE / Back** 查看中文按键说明。同时安装宽屏时可用右摇杆上下移动镜头，扳机缩放。中文提示使用 Windows 黑体，缺少该字体时部分提示可能不显示。
- 提示跟随最近操作的设备。若 Steam 输入将 DualSense 转成 Xbox 设备，游戏看到的将是 Xbox 按键。原生静态帮助插图不随设备切换。

## 兼容与还原

| 游戏参数 | Steam 游戏 | 参考 Build ID |
| --- | --- | --- |
| `classic` | Kingdom Rush | 24662480 |
| `frontiers` | Kingdom Rush Frontiers | 24662442 |
| `origins` | Kingdom Rush Origins | 24662341 |
| `vengeance` | Kingdom Rush Vengeance | 22944017 |
| `alliance` | Kingdom Rush Alliance | 22337238 |

最终以 [builds.json](builds.json) 中的文件哈希为准。若出现 unknown、备份损坏或输出不匹配，请停止安装并检查游戏版本、其他模组和原版备份。使用源码时也请检查 Python 环境。不要把旧版备份覆盖到更新后的游戏上。Steam 更新或验证游戏文件可能移除补丁。

- 关闭游戏后，执行 `python patch.py restore` 还原全部检测到的游戏。备份会保留。游戏须位于支持硬链接的可写卷，例如 NTFS。
- 若当前是已识别的补丁版且旁边没有备份，可添加 `--originals "原版备份目录"`，目录内文件须按 `游戏名.exe.bak` 命名。安装器仍会验证哈希。
- 所选文件全部生成和校验成功后才开始替换。替换以单个游戏为单位。若文件被占用，先关闭游戏，再运行 status 确认各款状态。
- [测试与实现说明](TESTING.md) 包含验证范围、限制和本地测试命令。

本项目仅提供适配代码和工具，不提供游戏、存档或原版资源。需要自行安装对应的 Steam 游戏。项目与 Ironhide Game Studio 无隶属关系。
