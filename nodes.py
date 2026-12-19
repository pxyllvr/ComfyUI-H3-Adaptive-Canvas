"""
H3 Adaptive Canvas
Computes canvas, strip, and fit dimensions for side-by-side or top-bottom
H3 chaining while keeping the source region smaller than the generated region.

Portrait sources (width <= height) → left-to-right (side-by-side)
Landscape sources → top-to-bottom
"""

import torch
import math


class H3AdaptiveCanvas:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "out_width": ("INT", {"default": 1024, "min": 32, "max": 8192, "step": 32}),
                "out_height": ("INT", {"default": 1024, "min": 32, "max": 8192, "step": 32}),
                "strip_ratio": ("FLOAT", {"default": 0.54, "min": 0.1, "max": 0.9, "step": 0.01}),
                "multiple": ("INT", {"default": 32, "min": 1, "max": 128, "step": 1}),
            }
        }

    RETURN_TYPES = ("INT", "INT", "INT", "INT", "INT", "INT", "INT", "INT", "BOOLEAN")
    RETURN_NAMES = (
        "canvas_width",
        "canvas_height",
        "strip_width",
        "strip_height",
        "fit_width",
        "fit_height",
        "pad_x",
        "pad_y",
        "is_portrait",
    )
    FUNCTION = "compute"
    CATEGORY = "H3/Adaptive Canvas"

    def compute(self, image, out_width, out_height, strip_ratio, multiple):
        # Source dimensions from the image tensor (B, H, W, C)
        _, src_h, src_w, _ = image.shape
        src_w = int(src_w)
        src_h = int(src_h)

        out_w = int(out_width)
        out_h = int(out_height)
        ratio = float(strip_ratio)
        m = max(1, int(multiple))

        # Portrait if source is taller than (or equal to) wide
        is_portrait = src_w <= src_h

        # Strip size is a fraction of the generated side, snapped to multiple
        if is_portrait:
            # Side-by-side: strip is on the left, so strip width is the reduced dimension
            raw_strip = out_w * ratio
        else:
            # Top-bottom: strip is on top, so strip height is the reduced dimension
            raw_strip = out_h * ratio

        strip_size = max(m, int(round(raw_strip / m)) * m)

        if is_portrait:
            strip_w = strip_size
            strip_h = out_h
            canvas_w = strip_w + out_w
            canvas_h = out_h
        else:
            strip_w = out_w
            strip_h = strip_size
            canvas_w = out_w
            canvas_h = strip_h + out_h

        # Fit source inside the strip without stretching (letterbox/pillarbox)
        if src_w <= 0 or src_h <= 0:
            fit_w, fit_h = strip_w, strip_h
        else:
            scale = min(float(strip_w) / float(src_w), float(strip_h) / float(src_h))
            fit_w = max(1, int(round(src_w * scale)))
            fit_h = max(1, int(round(src_h * scale)))

        # Center the fitted image inside the strip
        pad_x = max(0, (strip_w - fit_w) // 2)
        pad_y = max(0, (strip_h - fit_h) // 2)

        return (
            canvas_w,
            canvas_h,
            strip_w,
            strip_h,
            fit_w,
            fit_h,
            pad_x,
            pad_y,
            is_portrait,
        )


NODE_CLASS_MAPPINGS = {
    "H3AdaptiveCanvas": H3AdaptiveCanvas,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "H3AdaptiveCanvas": "H3 Adaptive Canvas",
}
