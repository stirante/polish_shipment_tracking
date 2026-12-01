"""DPD courier parcels go to the door; PUDO parcels go to a point."""

import ast
import runpy
import unittest
from pathlib import Path


COMPONENT = Path(__file__).resolve().parents[1] / "custom_components" / "polish_shipment_tracking"
DELIVERY_TIMES = runpy.run_path(str(COMPONENT / "delivery_times.py"))


def _load_add_dpd_attributes():
    # Home Assistant is not installed here: load only the one method.
    tree = ast.parse((COMPONENT / "sensor.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_add_dpd_attributes":
            namespace = {}
            exec(compile(ast.Module(body=[node], type_ignores=[]), "sensor.py", "exec"), namespace)
            return namespace["_add_dpd_attributes"]
    raise AssertionError("_add_dpd_attributes not found")


ADD_DPD_ATTRIBUTES = _load_add_dpd_attributes()

HOME = {
    "name": "Jan Kowalski",
    "address": {"city": "Lublin", "postal_code": "20225", "address": "ulica Kwiatowa 1/2   PL", "country": "PL"},
}
PUDO = {
    "name": "Żabka",
    "pudo_type_group": "SHOP",
    "address": {"city": "Lublin", "postal_code": "20224", "address": "Migdałowa 2", "country": "PL"},
}


class Sensor:
    def __init__(self, parcel_data):
        self.parcel_data = parcel_data


def attributes(parcel_data):
    attrs = {}
    ADD_DPD_ATTRIBUTES(Sensor(parcel_data), attrs)
    return attrs


class DpdDeliveryPlaceTest(unittest.TestCase):
    def test_courier_delivery_is_a_door_delivery(self):
        attrs = attributes({"delivery": {"method": "COURIER", "point": HOME}, "delivery_point": HOME})
        self.assertNotIn("location", attrs)
        self.assertEqual(attrs["delivery_address"], "ulica Kwiatowa 1/2 PL, 20225, Lublin")
        place = DELIVERY_TIMES["delivery_place"]("dpd", attrs.get("location"), attrs.get("delivery_address"))
        self.assertTrue(DELIVERY_TIMES["is_home"](place))

    def test_pickup_point_delivery_keeps_the_point(self):
        attrs = attributes({"delivery": {"method": "PUDO", "point": PUDO}})
        self.assertEqual(attrs["location"], "Żabka, Migdałowa 2, 20224, Lublin")
        self.assertEqual(attrs["parcel_shop_type"], "SHOP")
        self.assertNotIn("delivery_address", attrs)

    def test_courier_delivery_without_address(self):
        attrs = attributes({"delivery": {"method": "COURIER", "point": {"name": "Jan"}}})
        self.assertNotIn("delivery_address", attrs)
        self.assertNotIn("location", attrs)


if __name__ == "__main__":
    unittest.main()
