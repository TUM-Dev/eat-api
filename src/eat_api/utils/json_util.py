from typing import Any


def order_json_objects(obj: Any) -> Any:
    """
    Recursively order all elements in a JSON object for order-insensitive comparison.
    Source:
    https://stackoverflow.com/questions/25851183/how-to-compare-two-json-objects-with-the-same-elements-in-a-different-order-equa
    """
    if isinstance(obj, dict):
        return sorted((k, order_json_objects(v)) for k, v in obj.items())
    if isinstance(obj, list):
        return sorted(order_json_objects(x) for x in obj)
    return obj
