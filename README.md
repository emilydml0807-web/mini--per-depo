# 喝水小狗 🐶

一只住在桌面上的白色博美像素小狗。平时它会摇尾巴、眨眼，偶尔散步；每隔 10 分钟，它会跳起来提醒你喝水。

![水杯图标](assets/water_cup.png)

## 功能

- 定时提醒喝水，默认每 10 分钟一次，可在右键菜单里改成 5～60 分钟
- 提醒时可点「喝啦！」记一杯，或点「等一下」2 分钟后再提醒
- 记录当天喝了几杯（按日期自动清零）
- 左键按住可拖动位置，单击查看今天的杯数和下次提醒时间
- 右键菜单：记一杯、测试提醒、改间隔、开关散步、退出
- 只依赖 Python 标准库，没有第三方包

## 运行

需要 Python 3（在 Python 3.12 上测试过，tkinter 通常已随 Python 一起安装）。

```bash
# Windows：双击 water_dog.pyw，或
python water_dog.pyw

# macOS / Linux
python3 water_dog.pyw

# 备用普通窗口模式（不透明背景，适合透明窗口显示异常的系统）
python3 water_dog.pyw --window
```

## 设置

打开 `water_dog.pyw`，修改文件开头的常量即可：

| 常量 | 默认值 | 说明 |
| --- | --- | --- |
| `INTERVAL_MIN` | `10` | 默认提醒间隔（分钟） |
| `SNOOZE_MIN` | `2` | 点「等一下」后的等待时间（分钟） |
| `REMIND_SECONDS` | `60` | 无人理会时提醒气泡的显示时长（秒） |
| `DOG_SIZE` | `2` | 小狗大小：1 迷你，2 小，3 大 |
| `SOUND` | `True` | 提醒时是否响铃 |
| `MESSAGES` | 若干句 | 提醒时随机显示的台词 |

计数和间隔保存在用户目录下的 `~/.water_dog.json`。

## 开机自启

- **Windows**：按 `Win + R`，输入 `shell:startup`，把 `water_dog.pyw` 的快捷方式放进去。
- **macOS**：「系统设置 → 通用 → 登录项」中添加对应的启动脚本或 `.app`。

## 已知问题

- 在部分 macOS 上，无边框透明窗口可能被系统隐藏。程序会每秒检查一次并把窗口叫回来；若仍有问题，请使用 `--window` 参数。
- 透明背景在 Windows 和 macOS 上的效果尚未在所有机型上测试，欢迎反馈。

## 许可

[MIT](LICENSE)
