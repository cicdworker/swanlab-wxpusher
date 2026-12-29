# SwanLab 实验结束通知

训练开始后可以离开终端。SwanLab 实验结束时，这个回调会通过 [WxPusher](https://wxpusher.zjiecode.com/?utm_source=swanlab&utm_medium=integration&utm_campaign=run-end&utm_content=guide-home) 给你发一条状态通知。看到「实验异常结束」就可以回到训练环境排查，看到「实验已完成」就可以检查指标。

这是 WxPusher 团队维护的独立 Python 回调，代码、测试和说明由 AI 辅助完成。适配目标为 [SwanLab v0.10.7](https://github.com/SwanHubX/SwanLab/releases/tag/v0.10.7)，需要把本仓库的文件放进自己的项目。

## 1. 先做模拟检查

在独立的 Python 环境中，安装 SwanLab，把 `swanlab_wxpusher.py` 和 `test_offline.py` 放到同一目录并在该目录运行以下命令。

```shell
python -m pip install "swanlab==0.10.7"
python -m unittest -v test_offline
```

测试拦截回调的 HTTP 请求，使用虚构令牌，无需配置收件账号。接入训练时只需保留 `swanlab_wxpusher.py`。

## 2. 确认手机收件

[获取个人推送令牌（SPT）](https://wxpusher.zjiecode.com/docs/spt.html?utm_source=swanlab&utm_medium=integration&utm_campaign=run-end&utm_content=guide-spt#get)。令牌以 `SPT_` 开头，拿到它的人可以向你发送消息。请通过训练平台的密钥管理功能把令牌注入环境变量 `WXPUSHER_SPT`，避免写入代码、实验配置、命令行参数和日志。

下面的示例会创建一个本地实验并**实际请求发送一条通知**。请仅在允许访问外部通知服务的环境运行。SwanLab 的 `mode="offline"` 控制实验记录模式，已注册的回调仍会联网。

```python
import os
import swanlab
from swanlab_wxpusher import WxPusherCallback

run = swanlab.init(
    project="check-notification",
    mode="offline",
    callbacks=[WxPusherCallback(spt=os.environ["WXPUSHER_SPT"])],
)
run.finish()
```

手机应收到「SwanLab 实验已完成」的通知。如果日志显示 `accepted`，仅表示服务接受了这次请求。未收到消息时，检查令牌对应的收件账号、终端通知权限和回调日志。

## 3. 接入训练脚本

将示例中的导入和 `callbacks` 参数加入现有的 `swanlab.init`，保留自己的实验模式和结束逻辑。若已有其他回调，追加到列表即可。多进程训练只在主进程注册。需要英文消息时加上 `language="en"`。要完全关闭通知，移除这个回调。

| SwanLab 结束状态 | 默认通知 |
| --- | --- |
| `success` | SwanLab 实验已完成。 |
| `crashed` | SwanLab 实验异常结束。 |
| `aborted` | SwanLab 实验已中止。 |

回调只把一个 SPT、固定状态文本和文本类型发给 WxPusher。不会把项目名、实验链接、训练参数或报错堆栈放进通知。多次实验的同类通知内容相同。进程被强制终止、断电或运行环境没有触发结束回调时，可能收不到通知。请求使用 10 秒连接和读取超时，不自动重试或跟随重定向。

已用 SwanLab 的通知基类、回调分发器和线程执行器进行隔离模拟验证，未做端到端训练或真实投递测试。
