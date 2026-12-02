# 通用目标检测服务

从已标定相机原语获取新帧，用 VLM / YOLO-OBB / 普通检测框定位目标；RGB-D 可输出基座系三维位置。

通过本包 config 绑定 provider；不得调用厂商 SDK 或猜测缺失模型/标定。

## robonix/service/perception/object_detect_for_arm/detect

输入输出封装在 request_json / result_json（inspect/stop 无输入）。失败时 ok=false，message 返回具体原因。
## robonix/service/perception/object_detect_for_arm/verify

输入输出封装在 request_json / result_json（inspect/stop 无输入）。失败时 ok=false，message 返回具体原因。

VLM 使用环境变量 VLM_BASE_URL、VLM_API_KEY、VLM_MODEL，图像会发送到所配端点。YOLO 需自备权重并安装 requirements-yolo.txt，不自动下载模型或切换后端。普通框只提供中心，不声称检测出了短轴。

完整字段、单位和运行条件见 README.md 与 config.spec。

## detect 输入与输出

输入为 `request_json`，例如：

```json
{"object_description":"绿色积木","calibration":"default","require_3d":false,"not_before":0}
```

`not_before` 为 Unix 秒，要求采集时间的保守下界不早于此值；0 表示只要求新鲜帧。`calibration` 对应 workcell.calibrations 的名字。三维模式要求 RGB-D 标定、已配准深度；腕部模式还要求同曝光时刻的 T_base_tool。

成功返回 `schema_version`、`observation` 和 `detection`。observation 含 observation_id、frame_id、camera_provider_id、camera_key、calibration_id、capture_stamp、capture_time_uncertainty_s、image_size 和 depth_valid；三维还含 rgbd 与 T_base_camera。detection 含置信度、bbox_xyxy 和 flat_top/side_pair/bbox 几何；三维包含 position_base_m、position_frame_id。没有可靠目标则失败，不虚构坐标。

## verify 输入与输出

同样使用 request_json，含 object_description、calibration；RGB-D 验证还需 expected_position_m（三维基座坐标，米），可选 tolerance_m（默认 0.04 m）。平面验证需要 VLM；三维验证重新检测并比较目标位置。返回 verified 和具体视觉/位置证据；这不能替代夹爪/手的持物反馈。
