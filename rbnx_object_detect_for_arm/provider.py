"""Package-local lifecycle entry; no sibling workspace imports."""

import importlib
import json
from pathlib import Path
from robonix_api import Err, Ok, Service
from .detector import ObjectDetectionForArm
from .wire import AtlasClient, respond

provider = Service(
    id="object_detect_for_arm",
    namespace="robonix/service/perception/object_detect_for_arm",
    pkg_root=Path(__file__).resolve().parents[1],
)
component = None
client = None


@provider.on_init
def initialize(config):
    global component, client
    try:
        bindings = {
            group: config[key]
            for group, key in {"camera": "camera_provider_id"}.items()
        }
        client = AtlasClient(provider, bindings)
        component = ObjectDetectionForArm(config, client)
        return Ok()
    except Exception as error:
        return Err(str(error))


@provider.on_activate
def activate():
    return Ok() if component is not None else Err("Provider must be initialized")


@provider.on_shutdown
@provider.on_deactivate
def shutdown():
    if client is not None:
        client.close()
    return Ok()


def dispatch(tool, request):
    if component is None:
        raise RuntimeError("Provider must be initialized")
    handler = getattr(component, tool)
    return (
        handler(json.loads(request.request_json))
        if hasattr(request, "request_json")
        else handler()
    )


TOOLS = {
    "detect": (
        "Exchange",
        "Locate a described target in a fresh configured camera frame. request_json: object_description, calibration, require_3d, not_before. Read-only; no robot movement.",
    ),
    "verify": (
        "Exchange",
        "Read fresh visual holding/position evidence. request_json contains object_description and, for RGB-D, expected_position_m. Does not move or operate the tool.",
    ),
}


def register(tool, message, description):
    types = importlib.import_module("pick_pilot_mcp")
    response_type = getattr(types, message + "_Response")

    async def handler(request):
        return await respond(response_type, dispatch, tool, request)

    handler.__name__ = tool
    handler.__annotations__ = {
        "request": getattr(types, message + "_Request"),
        "return": response_type,
    }
    provider.mcp(
        "robonix/service/perception/object_detect_for_arm" + "/" + tool, description=description
    )(handler)


for name, (message, description) in TOOLS.items():
    register(name, message, description)

if __name__ == "__main__":
    provider.run()
