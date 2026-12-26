"""Private runtime contract checks. No network, gated weights or real inference."""

import base64
import io
import os
import unittest
from unittest.mock import Mock, patch

import einops
import torch
import torchvision
from fastapi import HTTPException
from PIL import Image

from patram_runtime import server

REVISION = "a" * 40


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        stream = io.BytesIO()
        Image.new("RGB", (18, 12), "white").save(stream, "PNG")
        self.request = server.ReadRequest(
            image_base64=base64.b64encode(stream.getvalue()).decode(),
            prompt="Read total",
            revision=REVISION,
        )
        self.enterContext(patch.dict(os.environ, {"PATRAM_API_KEY": "fixture"}))
        self.enterContext(
            patch.multiple(
                server,
                MODEL_REVISION=REVISION,
                _processor=None,
                _model=None,
                HF_TOKEN=None,
                LOCAL_FILES_ONLY=True,
            )
        )
        self.cuda = self.enterContext(patch.object(server.torch, "cuda"))
        self.cuda.is_available.return_value = True
        self.cuda.get_device_name.return_value = "fixture"
        self.processor = self.enterContext(patch.object(server.AutoProcessor, "from_pretrained"))
        self.load = self.enterContext(
            patch.object(server.AutoModelForImageTextToText, "from_pretrained")
        )

    def test_vision_packages(self):
        sample = torchvision.transforms.functional.pil_to_tensor(Image.new("RGB", (18, 12)))
        self.assertEqual(einops.rearrange(sample, "c h w -> h w c").shape, (12, 18, 3))

    def test_no_gpu_does_not_load_weights(self):
        self.cuda.is_available.return_value = False
        self.assertEqual(server.health()["status"], "no_gpu")
        with self.assertRaises(RuntimeError):
            server._load()
        self.load.assert_not_called()

    def test_failed_initialization_stays_cold(self):
        self.load.return_value.eval.side_effect = RuntimeError("fixture init failure")
        with self.assertRaises(RuntimeError):
            server._load()
        self.assertEqual(server.health()["status"], "cold")
        self.assertIsNone(server._processor)
        self.assertIsNone(server._model)

    def test_reject_invalid_credentials_revision_and_image(self):
        for token, fields, status in [
            ("", {}, 401),
            ("Bearer fixture", {"revision": "main"}, 409),
            ("Bearer fixture", {"image_base64": "!!"}, 422),
        ]:
            with self.assertRaises(HTTPException) as err:
                server.read_document(self.request.model_copy(update=fields), token)
            self.assertEqual(err.exception.status_code, status)
        self.load.assert_not_called()

    def test_read_passes_image_first_and_decodes_only_new_tokens(self):
        model = self.load.return_value
        model.device = torch.device("cpu")
        model.generate.return_value = torch.tensor([[1, 2, 3, 4]])
        processor = self.processor.return_value
        processor.apply_chat_template.return_value = {"input_ids": torch.tensor([[1, 2]])}
        processor.decode = Mock(return_value='{"found":false}')
        result = server.read_document(self.request, "Bearer fixture")
        content = processor.apply_chat_template.call_args.args[0][0]["content"]
        self.assertEqual(content[0]["image"].size, (18, 12))
        self.assertEqual(content[1]["text"], self.request.prompt)
        self.assertEqual(processor.decode.call_args.args[0].tolist(), [3, 4])
        self.assertEqual(result["revision"], REVISION)
        self.assertEqual(self.load.call_args.kwargs["revision"], REVISION)
        self.assertEqual(server.health()["status"], "ready")
        server._load()
        self.load.assert_called_once()
