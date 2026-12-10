# robonix.service.object_detect_for_arm

通用目标检测服务，版本 0.2.0。从已标定相机原语获取新帧，用 VLM / YOLO-OBB / 普通检测框定位目标；RGB-D 可输出基座系三维位置。

## 独立发布与构建

**本目录就是完整包根目录，可以单独复制到新仓库提交。** 无父目录 lib、公共脚本、源码软链接或其他三个包的 Python 导入依赖。调用其他服务/原语只走 Atlas 契约。

```bash
cd <本包目录>
rbnx validate .
rbnx build -p .
```

需要 Robonix CLI/系统组件、`rbnx path robonix-api` 可用、uv 和 Python 3.11。依赖只装入本包 `rbnx-build/venv`；入口和构建脚本都在本包。独立构建不需要连接机器人、相机或 VLM。

源码仓库：https://github.com/syswonder/service-object-detect-for-arm-rbnx 。部署时通过 `url` 与 `branch: v0.2.0` 引用，开发时可改用 `path`；设置组件 config 后再由 `rbnx boot` 管理生命周期。配置示例见 [config.example.yaml](config.example.yaml)，逐字段说明见 [config.spec](config.spec)，调用语义见 [CAPABILITY.md](CAPABILITY.md)。

## 目录

```text
package_manifest.yaml       包元数据、入口、能力与依赖
capabilities/               本包声明的接口及 IDL
rbnx_object_detect_for_arm/              本包实现及私有工具模块
scripts/build.sh            独立构建
scripts/start.sh            独立入口
requirements.txt            Python 运行/构建依赖
config.spec                 配置字段说明
config.example.yaml         不含设备私有数据的示例
LICENSE                     MIT
```

## 运行边界

VLM 使用环境变量 VLM_BASE_URL、VLM_API_KEY、VLM_MODEL，图像会发送到所配端点。YOLO 需自备权重并安装 requirements-yolo.txt，不自动下载模型或切换后端。普通框只提供中心，不声称检测出了短轴。

工位配置需要提供 frame_id、标定文件、示教准备位、命名地点、工作区、速度上限及到位容差。标定、URDF、TCP、准备位、手型和实际设备参数由机器人部署仓库保存。本包不包含实机 SDK、私有标定、模型权重、凭据或运行记录。距离为米、机械臂关节为弧度、灵巧手按标准 hand 契约使用归一化值 [0,1]、四元数为 xyzw；旧平面标定文件中的 mm 字段在读取时转换。

## 接口

- `robonix/service/perception/object_detect_for_arm/detect`（MCP）
- `robonix/service/perception/object_detect_for_arm/verify`（MCP）

新增复合 JSON 契约仍是本地草案；登记社区前应与核心统一接口版本。相同 pick 命名空间的不同实现不应在同一部署中混用。

## 可切换的 YOLO / VLM 后端

`backend: vlm` 沿用原来的 VLM、提示词和 `.env`；不会加载 YOLO 模型或应用 `yolo_roi_px`。`backend: yolo` 按 `yolo_model_path` 加载模型。ONNX 模型使用可选 CPU ONNX Runtime（`requirements-yolo-onnx.txt`），`.pt` 等模型使用可选 Ultralytics（`requirements-yolo.txt`）。不自动下载权重，也不因失败切换后端。ONNX 支持包含 names/task 元数据、未内置 NMS 的 Ultralytics OBB 导出；不支持的布局会报错。

部署可配置 `yolo_imgsz: 1024`、`yolo_iou: 0.45`、`yolo_roi_px: [x0,y0,x1,y1]`。ROI 使用原图像素，空列表表示全图。预测框在返回标准 detection 前会加回 ROI 偏移；下游标定和 pick 接口不变。不能把裁剪局部像素直接送入标定。

换模型只需更换权重路径、匹配输入尺寸和类别别名；类别或相机坐标不写在通用服务代码里。中文描述通过 `yolo_class_aliases_json` 映射到模型英文类别名。多实例用 `selection` 明确配置；`unique` 遇到两个同类会拒绝，`rightmost/leftmost/largest/highest_confidence` 会确定性选择一个。
