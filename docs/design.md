# 家庭封面

首页每张照片只用一种排版。地域在左上角，亲笔宣言靠左下，署名和菜名在下方。照片中的人和菜是主角。原话不改、不截断，译文出现时保留原文。私藏可以暂缺照片。公开发布需要一张封面，页面提示选择大厨和菜品的合照。还需填写家人署名、关系、菜名、原话语言、传承国家或地区、亲笔宣言、食材和做法。

编辑顺序为家人、菜谱、家庭记忆、笔记与保存。保存私藏直接保存。点「公开发布」进入独立的「欢迎分享给全世界」页，此时还未公开。必选英文常驻，其他语种归在默认收起的「其他语言」中。每个语种单独复制当前原文的翻译指令，回复贴回对应语种，顺序不限。英文原文无需再翻译为英文，其余原文须有英文译文。最后点击「公开发布」才发布。

标题栏右侧常驻账号和语言两个图标。首页正文提供搜索，账号页集中放家庭相册、收藏、信箱、相册设置、社区与申诉以及退出。新增菜谱从家庭相册或首页正文进入。

## 正式 Logo

[双行手绘字标](../static/logo.svg) 是 Mama’s Recipe 的正式 Logo。上排 MAMA’S，下排 RECIPE。保留原字形、描边、配色和倾角。横向导航使用[横版字标](../static/masthead.svg)。

运行 `.venv/bin/python ops/offline/brand.py` 从正式 SVG 导出透明 PNG、网站图标和分享图。分享图的字标保持在中央正方形内，方便不同平台裁切。

## 颜色与轮廓

以红发探险家三联原画为基准。原画 2172 × 724，坐标从左上角零起算。网页、分享卡与长辈页共用 [主题变量](../static/theme.css)。

|用途|颜色|取样位置|
|---|---|---|
|米白|#fff5e4|847,390|
|浅纸色|#fffaf0|241,460|
|焦糖橙|#e98449|1716,454|
|卡其|#bc9a77|985,415|
|砖红|#ac4028|1247,256|
|深棕|#41231c|401,576|
|发色|#cf4b32|1548,112|
|橙色高光|#fa9858|1681,177|

照片以外尽量留白。深棕勾边沿用画本的圆角与帽檐的弧度。图标使用 24 单位画布与圆头线，控件圆角 13px，主容器 22px。橙红集中在刊头和第一行宣言。每幅照片最多一枚小贴纸，优先留出人脸，空间不足就省略。佑酱分别在采访、翻相册、信箱、试做、收获认可与发布反馈中出现。插画不带文字。

## 一张照片的生命周期

封面内容由记录者选择。不识别人脸或菜品，不根据构图拦截发布。

1. 在整份文档预览页选择照片。符合尺寸的图片在浏览器按原比例缩放至短边约 512、长边不超过 768 像素，宽高取 32 的倍数。独立 Worker 做一次人像抠图，再将透明度按面积平均到 192 × 192。处理期间仍可立即保存原照。换图、超时或提交时终止任务。浏览端不运行分割模型。
2. 分割结果仅用作上沿的局部透明蒙版。沿用完整照片作底，蒙版在画面高度 24% 至 43% 间渐隐。下半部完全保留原照片里的食物、盘子和手。宣言向下排版，避免遮菜。未通过面积与上下边缘检查、过小、比例极端、设备不支持或加载失败时，直接显示普通照片。边缘判断不能识别所有食物，发布者可切回原照。
3. 用户选用漫画封面时，将 192 × 192 灰度 JPEG 蒙版作为同一照片的可选 mask 变体上传，限 24,000 字节。原始无滤镜压缩照、缩略图与暖色版仍独立存放。保存、直传、限额、权限、清理与备份复用原有机制。照片单独公开前不对外提供蒙版。菜谱保存成功后，服务器将斜切、人物、描边和贴纸合成透明 WebP，只为当前版本及仍在展示的公开版本保留所用大图和缩略图。换图、移除、删除或撤回提交成功时立即清理不再使用的成品，历史版本仍可查看原照片。详情和列表按原照片权限直接读取成品，宣言仍是网页文字。缺少成品时只显示普通照片。编辑预览和制作海报仍可用蒙版。
4. 验收时检查双人同框、端盘、炒锅、纯菜品和断网。验证原照切换、不等待推理直接保存、单独公开、匿名回看及收回照片。模拟设备不能替代真实的微信内置浏览器和移动网络验证。

### 弱网与省流量

当浏览器发送 `Save-Data: on`、报告 `navigator.connection.saveData`，或当前 `effectiveType` 为 `slow-2g`、`2g`、`3g`，符合尺寸的照片先按原照预览。可以直接私藏，也可以点「试试漫画封面」。每次换图重新检查，失败不重试。未提供这些信号的设备沿用自动生成。网页不主动测速、不根据地区判断，也不为检测网络发送额外请求。这里的网络等级仅为浏览器提供的估计，不表示实际运营商制式。

本地 Chromium、WebKit 冷启动用同一张合成双人照，原先选图后请求 worker、运行库及模型共 5 个文件，未压缩 17,444,306 字节。省流量时点击前为 0，主动选择后才请求这 5 个文件。实际流量取决于缓存、传输压缩和连接中断情况。九语在 320 像素视口模拟仅有请求头的浏览器，核对选图、授权、无横向滚动。自动回归运行 `python manage.py test kitchen.browser_direct.CoverFlow`。仍须真机检查浏览器是否报告信号，不能把模拟网络类型当成大陆三网的现场结果。

## 本地组件与授权

- [MODNet](https://github.com/ZHKKKe/MODNet) 使用 [Xenova 半精度 ONNX](https://huggingface.co/Xenova/modnet/blob/fa2fa546052fba4c08921230a26cc69a333fca12/onnx/model_fp16.onnx)，文件 modnet.onnx，保留 [Apache 2.0](../static/seg/MODNet-LICENSE)。SHA-256 为 25f165da9bfd30830a575f1f0490f1acd995975cb349bc02f3d79332e1fe5cf6。量化版在深色背景上漏掉发际，半精度版和全精度版均能分离侧面阴影。已保存的蒙版仍按原格式读取，显示时先插值再收紧过渡。原照、人物放大和描边比例不变。
- [ONNX Runtime Web 1.22.0](https://github.com/microsoft/onnxruntime/tree/v1.22.0/js/web) 使用 npm 发布包 dist 目录内的 ort.wasm.min.js 和配套 ort-wasm-simd-threaded.mjs、wasm 文件。保留 [MIT 许可](../static/seg/ORT-LICENSE) 与 [第三方声明](../static/seg/ORT-ThirdPartyNotices.txt)。CPU 单线程，无 GPU 依赖。静态组件首载约 24.3 MB，压缩前计，生产配置缓存七天。更新这组文件时需同步更换版本路径，避免混用缓存。
- 静态资源和模型由本站提供。无远程推理、模型账户、付费接口或家庭照片训练。合成样片只在本地验收，公开仓库不含家庭投稿或本地试跑数据。

## First public recipe

One celebration per family, after a successful public release. The primary action opens the recorder and cook sharing choices. The secondary action opens the original family page. Never display invented popularity counts. Preserve the cook’s relationship to the recorder, or the exact cook credit if unspecified. Chinese headline lines break after 创立了, with 一个全球后援会！ kept together. Other locales define their own semantic lines and wrapping units. Keep the same type sizes for long names and respect reduced motion.

Migration 0017 marks albums with evidence of past publication, including surviving public activity. A historical withdrawal that left no evidence cannot be distinguished from an unpublished draft. Future withdrawals retain the milestone.

## 亲笔宣言

导入预览、手动编辑和发布前补写共用一个输入区。标题最醒目，示例仅作占位。空框里点感叹号或按退格可以隐藏提示。写好后主动点它，才会按界面语言插入可删改的标点。已有句末标点时收起提示。未点过的提示和示例都不进入表单、封面、草稿或公开内容。草稿允许留空，公开前必须亲笔填写。
