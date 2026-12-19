"""
H3 Auto Concatenate
Concatenates 2+ images automatically:
  - Portrait  (width <= height) -> left to right
  - Landscape (width > height)  -> top to bottom

Uses ComfyUI V3 Autogrow so only the next free input is shown.
"""

import torch
import torch.nn.functional as F

from comfy_api.latest import io


class H3AutoConcatenate(io.ComfyNode):
    """
    Joins multiple images in the most practical direction based on aspect ratio.
    Portrait images stack horizontally; landscape images stack vertically.
    """

    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="H3AutoConcatenate",
            display_name="H3 Auto Concatenate",
            category="H3/Image",
            inputs=[
                io.Autogrow.Input(
                    "images",
                    template=io.Autogrow.TemplatePrefix(
                        input=io.Image.Input("image"),
                        prefix="image_",
                        min=2,
                        max=8,
                    ),
                ),
                io.Boolean.Input(
                    "match_size",
                    default=False,
                    tooltip="Resize all images to match the first image's size before joining",
                ),
            ],
            outputs=[
                io.Image.Output(display_name="image"),
            ],
        )

    @classmethod
    def execute(cls, images: io.Autogrow.Type, match_size: bool = False) -> io.NodeOutput:
        # images is a dict-like of connected image_N inputs
        collected = []
        for key in sorted(images.keys(), key=lambda k: int(k.split("_")[-1]) if k.split("_")[-1].isdigit() else 0):
            img = images[key]
            if img is not None:
                collected.append(img)

        if len(collected) < 2:
            raise ValueError("H3 Auto Concatenate requires at least 2 images")

        # Direction from the first image
        first = collected[0]
        _, h, w, _ = first.shape
        is_portrait = w <= h

        # Optionally resize all to the first image's spatial size
        if match_size:
            target_h, target_w = h, w
            resized = []
            for img in collected:
                if img.shape[1] != target_h or img.shape[2] != target_w:
                    t = img.permute(0, 3, 1, 2)
                    t = F.interpolate(t, size=(target_h, target_w), mode="bilinear", align_corners=False)
                    img = t.permute(0, 2, 3, 1)
                resized.append(img)
            collected = resized

        # Concatenate along the appropriate axis
        # IMAGE tensors are (B, H, W, C)
        if is_portrait:
            result = torch.cat(collected, dim=2)
        else:
            result = torch.cat(collected, dim=1)

        return io.NodeOutput(result)


NODE_CLASS_MAPPINGS = {
    "H3AutoConcatenate": H3AutoConcatenate,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "H3AutoConcatenate": "H3 Auto Concatenate",
}
