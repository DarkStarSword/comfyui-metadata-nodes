from comfy.comfy_types import IO, ComfyNodeABC, InputTypeDict
import os
import folder_paths
import node_helpers
from PIL import Image, ImageOps, ImageSequence
import numpy as np
import torch
import comfy.model_management

# Try to import the original LoadImage node for delegation
try:
    # Try importing from the main nodes module
    from nodes import LoadImage as OriginalLoadImage
    HAS_ORIGINAL_LOADIMAGE = True
except ImportError:
    # If not available, we'll use our own implementation
    HAS_ORIGINAL_LOADIMAGE = False

class LoadImageWithMetadata(ComfyNodeABC):
    """Load an image from disk while preserving ComfyUI workflow metadata from PNG.

    This is a drop-in replacement for ComfyUI's built-in Load Image node,
    but it preserves the embedded workflow metadata instead of stripping it.
    """

    DESCRIPTION = """Load image from disk with ComfyUI workflow metadata preserved.

    Works with PNG files that contain ComfyUI metadata.
    """

    CATEGORY = "image/load"

    @classmethod
    def INPUT_TYPES(s) -> InputTypeDict:
        if HAS_ORIGINAL_LOADIMAGE:
            # Delegate INPUT_TYPES to the original node
            return OriginalLoadImage.INPUT_TYPES()
        else:
            # Fallback to our own implementation
            input_dir = folder_paths.get_input_directory()
            files = [f for f in os.listdir(input_dir) if os.path.isfile(os.path.join(input_dir, f))]
            return {
                "required":
                    {"image": (sorted(files), {"image_upload": True})},
            }

    RETURN_TYPES = (IO.IMAGE, IO.STRING)
    RETURN_NAMES = ("image", "workflow_metadata")
    FUNCTION = "load_image"
    OUTPUT_NODE = True

    def load_image(self, image):
        """Load image and preserve metadata."""

        image_path = folder_paths.get_annotated_filepath(image)

        # Delegate to original implementation if available
        if HAS_ORIGINAL_LOADIMAGE:
            # Call original LoadImage to get the image tensor and mask
            image_tensor, mask_tensor = OriginalLoadImage.load_image(image)
        else:
            # Our own implementation
            img = Image.open(image_path)
            output_images = []
            output_masks = []
            w, h = None, None
            dtype = comfy.model_management.intermediate_dtype()

            for i in ImageSequence.Iterator(img):
                i = ImageOps.exif_transpose(i)

                if i.mode == 'I':
                    i = i.point(lambda i: i * (1 / 255))
                image = i.convert("RGB")

                if len(output_images) == 0:
                    w = image.size[0]
                    h = image.size[1]

                if image.size[0] != w or image.size[1] != h:
                    continue

                image = np.array(image).astype(np.float32) / 255.0
                image = torch.from_numpy(image)[None,]
                if 'A' in i.getbands():
                    mask = np.array(i.getchannel('A')).astype(np.float32) / 255.0
                    mask = 1. - torch.from_numpy(mask)
                elif i.mode == 'P' and 'transparency' in i.info:
                    mask = np.array(i.convert('RGBA').getchannel('A')).astype(np.float32) / 255.0
                    mask = 1. - torch.from_numpy(mask)
                else:
                    mask = torch.zeros((64,64), dtype=torch.float32, device="cpu")
                output_images.append(image.to(dtype=dtype))
                output_masks.append(mask.unsqueeze(0).to(dtype=dtype))

            if len(output_images) > 1:
                image_tensor = torch.cat(output_images, dim=0)
                mask_tensor = torch.cat(output_masks, dim=0)
            else:
                image_tensor = output_images[0]
                mask_tensor = output_masks[0]

        # Load the original image to get metadata
        img = Image.open(image_path)
        metadata = img.info.get("workflow", None)

        return (image_tensor, metadata)