"""
H3 Snap Length
Snaps a desired duration (seconds) to the next H3-compatible frame count (17n + 5).

No shot or overlap logic — just the frame length H3 accepts cleanly.
Assumes 24 fps for the seconds↔frames conversion.
"""

from comfy_api.latest import io


H3_FPS = 24
GRID = 17
OFFSET = 5


def snap_frames(desired_seconds: int) -> int:
    """Return the next 17n+5 frame count that covers the desired seconds."""
    target = desired_seconds * H3_FPS
    if target <= OFFSET:
        return OFFSET
    n = (target - OFFSET + GRID - 1) // GRID  # ceil
    return int(GRID * n + OFFSET)


class H3SnapLength(io.ComfyNode):
    @classmethod
    def define_schema(cls) -> io.Schema:
        return io.Schema(
            node_id="H3SnapLength",
            display_name="H3 Snap Length",
            category="H3/Video",
            inputs=[
                io.Int.Input("seconds", default=5, min=1, max=60,
                             tooltip="Desired clip length in whole seconds"),
            ],
            outputs=[
                io.Int.Output(display_name="frames"),
                io.Int.Output(display_name="length (INT)"),
                io.Float.Output(display_name="length (FLOAT)"),
            ],
        )

    @classmethod
    def execute(cls, seconds: int) -> io.NodeOutput:
        frames = snap_frames(seconds)
        seconds_float = round(frames / H3_FPS, 2)
        seconds_int = int(round(seconds_float))
        return io.NodeOutput(frames, seconds_int, seconds_float)
