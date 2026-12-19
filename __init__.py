"""
H3 Adaptive Canvas Sizer
Single node that computes all sizes for the adaptive side-by-side / top-bottom canvas.
out_width / out_height are the generated region size; the strip is added to form the canvas.
"""

import math


class H3AdaptiveCanvasSizer:
    """
    Computes canvas, strip, fit, and pad values for the H3 chaining layout.

    Portrait sources  -> side-by-side (source left, generate right)
    Landscape sources -> top-bottom   (source top, generate bottom)

    out_width / out_height are the generated region size (from H3 Resolution Selector).
    The strip is added to form the full canvas. Size the selector to whatever
    megapixel budget you want for the generated region.
    """

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "image": ("IMAGE",),
                "out_width": ("INT", {"default": 1024, "min": 32, "max": 8192, "step": 32}),
                "out_height": ("INT", {"default": 1024, "min": 32, "max": 8192, "step": 32}),
                "strip_ratio": ("FLOAT", {"default": 0.54, "min": 0.1, "max": 0.9, "step": 0.01}),
                "multiple": ("INT", {"default": 32, "min": 8, "max": 128, "step": 8}),
            }
        }

    RETURN_TYPES = (
        "INT", "INT",   # canvas_w, canvas_h
        "INT", "INT",   # scale_w, scale_h  (strip size)
        "INT", "INT",   # gen_w, gen_h      (generated region, same as inputs)
        "INT", "INT",   # fit_w, fit_h
        "INT", "INT",   # pad_x, pad_y
        "INT", "INT",   # crop_x, crop_y    (for "rendered side only")
        "BOOLEAN",      # is_portrait
    )
    RETURN_NAMES = (
        "canvas_w", "canvas_h",
        "scale_w", "scale_h",
        "gen_w", "gen_h",
        "fit_w", "fit_h",
        "pad_x", "pad_y",
        "crop_x", "crop_y",
        "is_portrait",
    )
    FUNCTION = "compute"
    CATEGORY = "H3/Adaptive"

    def compute(self, image, out_width, out_height, strip_ratio, multiple):
        # Source dimensions from the image tensor (B, H, W, C)
        src_h = int(image.shape[1])
        src_w = int(image.shape[2])

        # Portrait check on the source aspect
        is_portrait = src_w <= src_h

        # Generated region is the selector size
        gen_w = out_width
        gen_h = out_height

        # Strip size (smaller reference region)
        base = out_width if is_portrait else out_height
        strip_size = int(round(base * strip_ratio / multiple)) * multiple
        strip_size = max(multiple, strip_size)

        # Canvas = strip + generated
        if is_portrait:
            # Side-by-side: strip on the left
            canvas_w = strip_size + gen_w
            canvas_h = gen_h
            scale_w = strip_size
            scale_h = gen_h
        else:
            # Top-bottom: strip on the top
            canvas_w = gen_w
            canvas_h = strip_size + gen_h
            scale_w = gen_w
            scale_h = strip_size

        # Fit source inside the strip without stretching
        if src_w > 0 and src_h > 0:
            fit_scale = min(scale_w / src_w, scale_h / src_h)
        else:
            fit_scale = 1.0

        fit_w = max(1, int(round(src_w * fit_scale)))
        fit_h = max(1, int(round(src_h * fit_scale)))

        # Center the fitted image inside the strip
        pad_x = (scale_w - fit_w) // 2
        pad_y = (scale_h - fit_h) // 2

        # Crop offsets for extracting only the generated region
        crop_x = scale_w if is_portrait else 0
        crop_y = 0 if is_portrait else scale_h

        return (
            canvas_w, canvas_h,
            scale_w, scale_h,
            gen_w, gen_h,
            fit_w, fit_h,
            pad_x, pad_y,
            crop_x, crop_y,
            is_portrait,
        )


from .h3_auto_concatenate import NODE_CLASS_MAPPINGS as CONCAT_MAPPINGS
from .h3_auto_concatenate import NODE_DISPLAY_NAME_MAPPINGS as CONCAT_DISPLAY
from .h3_trim_image_batch_audio import NODE_CLASS_MAPPINGS as TRIM_MAPPINGS
from .h3_trim_image_batch_audio import NODE_DISPLAY_NAME_MAPPINGS as TRIM_DISPLAY
from .h3_snap_length import H3SnapLength

NODE_CLASS_MAPPINGS = {
    "H3AdaptiveCanvasSizer": H3AdaptiveCanvasSizer,
    "H3SnapLength": H3SnapLength,
}
NODE_CLASS_MAPPINGS.update(CONCAT_MAPPINGS)
NODE_CLASS_MAPPINGS.update(TRIM_MAPPINGS)

NODE_DISPLAY_NAME_MAPPINGS = {
    "H3AdaptiveCanvasSizer": "H3 Adaptive Canvas Sizer",
    "H3SnapLength": "H3 Snap Length",
}
NODE_DISPLAY_NAME_MAPPINGS.update(CONCAT_DISPLAY)
NODE_DISPLAY_NAME_MAPPINGS.update(TRIM_DISPLAY)

WEB_DIRECTORY = "./web"
