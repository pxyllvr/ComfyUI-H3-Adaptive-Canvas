import torch


class H3_TrimImageBatchWithAudio:
    """
    Extracts a sequential chunk from a full IMAGE batch, resampling from
    source_fps to the target fps so the output is exactly frames_per_scene
    frames covering the correct time window.

    source_fps is the rate of the incoming batch; fps is the target rate
    used for chunk timing, frame sampling, and audio trimming.
    """
    RETURN_TYPES = ("IMAGE", "AUDIO")
    RETURN_NAMES = ("images", "audio")
    FUNCTION = "trim"
    CATEGORY = "H3/Video"

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "images": ("IMAGE",),
                "frames_per_scene": ("INT", {"default": 97, "min": 1, "max": 10000}),
                "chunk_index": ("INT", {"default": 1, "min": 1, "max": 10000}),
                "overlap_frames": ("INT", {"default": 22, "min": 0, "max": 1000,
                                           "tooltip": "Frames of overlap with the previous piece (0 for piece 1)"}),
                "fps": ("FLOAT", {"default": 24.0, "min": 1.0, "max": 120.0, "step": 0.01,
                                  "tooltip": "Target FPS for chunk timing, sampling, and audio trim"}),
                "source_fps": ("FLOAT", {"default": 30.0, "min": 1.0, "max": 120.0, "step": 0.01,
                                         "tooltip": "FPS of the incoming images batch"}),
            },
            "optional": {
                "audio": ("AUDIO",),
            }
        }

    def trim(self, images, frames_per_scene, chunk_index, overlap_frames, fps, source_fps, audio=None):
        total_frames = images.shape[0]

        # Target-frame range for this chunk
        # chunk_index is 1-based (Geiru Shot Counter starts at 1)
        # Each piece after the first starts overlap_frames earlier so the
        # source reference aligns with the context frames held from the previous piece
        step = frames_per_scene - overlap_frames
        target_start = (chunk_index - 1) * step
        target_end = target_start + frames_per_scene

        # Sample source frames so output is exactly frames_per_scene long
        scale = source_fps / float(fps)
        indices = []
        for i in range(frames_per_scene):
            src_idx = int(round((target_start + i) * scale))
            src_idx = max(0, min(src_idx, total_frames - 1))
            indices.append(src_idx)

        # Build output batch by gathering source frames
        idx_tensor = torch.tensor(indices, dtype=torch.long, device=images.device)
        trimmed_images = images[idx_tensor]

        # Audio trimming uses target fps
        trimmed_audio = audio
        if audio is not None and isinstance(audio, dict) and "waveform" in audio:
            waveform = audio["waveform"]
            sample_rate = audio.get("sample_rate", 44100)

            start_time = target_start / float(fps)
            end_time = target_end / float(fps)

            start_sample = int(start_time * sample_rate)
            end_sample = int(end_time * sample_rate)

            if waveform.dim() == 3:
                end_sample = min(end_sample, waveform.shape[-1])
                start_sample = min(start_sample, end_sample)
                trimmed_waveform = waveform[:, :, start_sample:end_sample]
            elif waveform.dim() == 2:
                end_sample = min(end_sample, waveform.shape[-1])
                start_sample = min(start_sample, end_sample)
                trimmed_waveform = waveform[:, start_sample:end_sample]
            else:
                trimmed_waveform = waveform

            trimmed_audio = {
                "waveform": trimmed_waveform,
                "sample_rate": sample_rate
            }

        return (trimmed_images, trimmed_audio)


NODE_CLASS_MAPPINGS = {
    "H3_TrimImageBatchWithAudio": H3_TrimImageBatchWithAudio
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "H3_TrimImageBatchWithAudio": "H3 Trim Image Batch (with Audio)"
}
