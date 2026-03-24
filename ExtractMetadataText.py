from comfy.comfy_types import IO, ComfyNodeABC, InputTypeDict
import json

class ExtractMetadataText(ComfyNodeABC):
    """Extract text from an rgthree Display Any node in ComfyUI workflow metadata.

    Takes workflow metadata as a string input and extracts the text field
    from a specific Display Any (rgthree) node.
    """

    DESCRIPTION = """Extract text from Display Any node in workflow metadata.

    Pass the workflow metadata string from LoadImageWithMetadata node
    and optionally specify the node ID.
    """

    CATEGORY = "image/text"

    @classmethod
    def INPUT_TYPES(s) -> InputTypeDict:
        return {
            "required": {
                "workflow_metadata": (IO.STRING, {"tooltip": "ComfyUI workflow metadata string from LoadImageWithMetadata node"}),
            },
            "optional": {
                "node_id": (IO.INT, {"default": 0, "tooltip": "Node ID of the Display Any (rgthree) node (0 for auto-detect)"}),
            }
        }

    RETURN_TYPES = (IO.STRING,)
    RETURN_NAMES = ("extracted_text",)
    FUNCTION = "extract"

    def extract(self, workflow_metadata, node_id=0):
        """Extract text from Display Any node in workflow metadata."""

        # Parse workflow JSON
        try:
            workflow = json.loads(workflow_metadata)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in workflow metadata: {e}")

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
        nodes = workflow.get("nodes", {})
        for n in nodes:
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