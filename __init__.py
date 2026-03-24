"""
ComfyUI Custom Nodes for Image Metadata Extraction

Extracts text from rgthree Display Any nodes embedded in ComfyUI PNG metadata.
"""

# Import custom nodes
from .ExtractDisplayAnyText import ExtractDisplayAnyText
from .LoadImageWithMetadata import LoadImageWithMetadata

# Register node classes
NODE_CLASS_MAPPINGS = {
    "ExtractDisplayAnyText": ExtractDisplayAnyText,
    "LoadImageWithMetadata": LoadImageWithMetadata,
}

# Optional: Categories mapping for better organization
NODE_DISPLAY_NAME_MAPPINGS = {
    "ExtractDisplayAnyText": "Extract Display Any Text",
    "LoadImageWithMetadata": "Load Image with Metadata",
}

# For ComfyUI to discover custom nodes
__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]