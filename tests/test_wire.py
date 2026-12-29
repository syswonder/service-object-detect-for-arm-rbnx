import json
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from rbnx_object_detect_for_arm import wire


class WireTests(unittest.TestCase):
    def call(self, structured, text=None, is_error=False):
        reply = SimpleNamespace(
            isError=is_error,
            structuredContent=structured,
            content=[SimpleNamespace(text=text)] if text is not None else [],
        )

        class Session:
            async def __aenter__(self):
                return self

            async def __aexit__(self, *exc):
                return False

            async def initialize(self):
                pass

            async def call_tool(self, method, arguments):
                return reply

        class Http:
            async def __aenter__(self):
                return (None, None, None)

            async def __aexit__(self, *exc):
                return False

        edge = MagicMock(endpoint="http://127.0.0.1:1/mcp")
        atlas = MagicMock()
        atlas.connect_capability.return_value = edge
        client = wire.AtlasClient(SimpleNamespace(id="consumer"), {"detector": "det"})
        with patch.object(wire, "ATLAS", atlas), \
                patch.object(wire, "streamablehttp_client", lambda *a, **k: Http()), \
                patch.object(wire, "ClientSession", lambda *a, **k: Session()):
            return client.call("detector", "detect", request_json="{}")

    def test_unwraps_fastmcp_result_wrapper(self):
        wrapped = {"result": {"ok": True, "images": {"rgb": "x"}}}
        self.assertEqual(
            self.call(wrapped), {"ok": True, "images": {"rgb": "x"}}
        )

    def test_flat_structured_content_is_unchanged(self):
        flat = {"ok": True, "images": {"rgb": "x"}}
        self.assertEqual(self.call(flat), flat)

    def test_none_structured_content_uses_text_json(self):
        flat = {"ok": True, "images": {"rgb": "x"}}
        self.assertEqual(self.call(None, text=json.dumps(flat)), flat)

    def test_ok_false_raises_value_error(self):
        with self.assertRaisesRegex(ValueError, "NO_TARGET"):
            self.call({"result": {"ok": False, "message": "NO_TARGET"}})
        with self.assertRaisesRegex(ValueError, "NO_TARGET"):
            self.call({"ok": False, "message": "NO_TARGET"})

    def test_result_json_in_wrapped_response_is_decoded(self):
        result = {"found": True}
        wrapped = {"result": {"ok": True, "message": "", "result_json": json.dumps(result)}}
        self.assertEqual(self.call(wrapped), result)


if __name__ == "__main__":
    unittest.main()
