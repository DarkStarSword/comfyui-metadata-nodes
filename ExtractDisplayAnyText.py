from comfy.comfy_types import IO, ComfyNodeABC, InputTypeDict
from PIL import Image, ImageOps, ImageSequence
import json
import numpy as np
import torch
import comfy.model_management

class ExtractDisplayAnyText(ComfyNodeABC):
    """Extract text from an rgthree Display Any node embedded in a ComfyUI PNG.

    The node takes a PNG image that contains ComfyUI workflow metadata and extracts
    the text field from a specific Display Any (rgthree) node.
    """

    DESCRIPTION = """Extract text from rgthree Display Any node embedded in ComfyUI PNG.

    Load a PNG image with ComfyUI metadata and extract text from a Display Any (rgthree) node.
    """

    CATEGORY = "image/text"

    @classmethod
    def INPUT_TYPES(s) -> InputTypeDict:
        return {
            "required": {
                "image": (IO.IMAGE, {"tooltip": "ComfyUI PNG with embedded workflow metadata"}),
            },
            "optional": {
                "node_id": (IO.INT, {"default": 0, "tooltip": "Node ID of the Display Any (rgthree) node (0 for auto-detect)"}),
            }
        }

    RETURN_TYPES = (IO.STRING,)
    RETURN_NAMES = ("extracted_text",)
    FUNCTION = "extract"

    def extract(self, image, node_id=0):
        """Extract text from Display Any node in PNG metadata."""

        # image is a tuple: (image_tensor, metadata_dict) from the custom LoadImageWithMetadata node
        if isinstance(image, tuple):
            image_tensor, metadata_dict = image
        else:
            image_tensor = image

        # Convert tensor to PIL image to access metadata
        # Process frames if multiple exist (ComfyUI loads animated PNGs as multiple frames)
        output_images = []
        output_masks = []
        w, h = None, None
        dtype = comfy.model_management.intermediate_dtype()

        # Handle tensor input - convert to image sequence
        if isinstance(image_tensor, torch.Tensor):
            # Single image tensor
            image_array = image_tensor.cpu().numpy()
            if image_array.ndim == 4:
                image_array = image_array[0]
            # Normalize to 0-255 uint8
            image_array = (image_array * 255).clip(0, 255).astype(np.uint8)
            # Transpose from CHW to HWC
            image_array = image_array.transpose(1, 2, 0)

            # Create PIL Image with original metadata
            pil_img = Image.fromarray(image_array)
            if 'A' in Image.Image.getbands():  # If RGBA
                pil_img = pil_img.convert("RGBA")

            # Get metadata from original PNG
            metadata = pil_img.info.get("workflow", None)
        else:
            # Already a PIL image with metadata
            pil_img = image_tensor
            metadata = pil_img.info.get("workflow", None)

        if metadata is None:
            raise ValueError("No ComfyUI workflow metadata found in PNG image")

        # Parse workflow JSON
        workflow = json.loads(metadata)

        # Find Display Any (rgthree) node
        if node_id <= 0:
            # Auto-detect single Display Any node
            display_nodes = []
            for node in workflow.get("nodes", []):
                if node.get("type") == "Display Any (rgthree)":
                    display_nodes.append(node["id"])

            if len(display_nodes) != 1:
                raise ValueError(
                    f"Found {len(display_nodes)} Display Any (rgthree) nodes. "
                    "Specify --node_id explicitly or ensure only one exists."
                )
            node_id = display_nodes[0]

        # Get node data
        node = None
        for n in workflow.get("nodes", {}):
            if n.get("id") == node_id:
                node = n
                break

        if node is None:
            raise ValueError(f"Node {node_id} not found in workflow")

        # Extract widgets_values
        widgets_values = node.get("widgets_values", [])

        if len(widgets_values) != 1:
            raise ValueError(
                f"Display Any node {node_id} has {len(widgets_values)} widget values. "
                "Expected exactly one text field."
            )

        return (widgets_values[0],)