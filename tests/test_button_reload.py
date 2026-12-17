"""Check per-parcel buttons come back after a config-entry reload."""

import ast
import unittest
from pathlib import Path
from types import SimpleNamespace


BUTTON_FILE = (
    Path(__file__).resolve().parents[1]
    / "custom_components"
    / "polish_shipment_tracking"
    / "button.py"
)


class ButtonReloadTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Load only the checked function: Home Assistant is not installed in
        # this repository's lightweight test environment.
        tree = ast.parse(BUTTON_FILE.read_text())
        selected = [
            node
            for node in tree.body
            if getattr(node, "name", None) == "_should_add_runtime_entity"
        ]
        future = ast.ImportFrom(
            module="__future__", names=[ast.alias(name="annotations")], level=0
        )
        module = ast.Module(body=[future, *selected], type_ignores=[])
        ast.fix_missing_locations(module)
        scope = {"ATTR_RESTORED": "restored"}
        exec(compile(module, str(BUTTON_FILE), "exec"), scope)
        cls.should_add = staticmethod(scope["_should_add_runtime_entity"])

    def check(self, state, owner="entry", entity_id="button.hide"):
        hass = SimpleNamespace(states=SimpleNamespace(get=lambda _: state))
        registry = SimpleNamespace(
            async_get=lambda _: SimpleNamespace(config_entry_id=owner)
        )
        entry = SimpleNamespace(entry_id="entry")
        return self.should_add(hass, registry, entry, entity_id)

    def test_new_or_stateless_button_is_added(self):
        self.assertTrue(self.check(None, entity_id=None))
        self.assertTrue(self.check(None))

    def test_placeholder_left_by_reload_is_replaced(self):
        state = SimpleNamespace(state="unavailable", attributes={"restored": True})
        self.assertTrue(self.check(state))

    def test_running_button_is_not_added_again(self):
        # Also when unavailable because the last update failed.
        for value in ("unknown", "unavailable"):
            state = SimpleNamespace(state=value, attributes={"action": "hide"})
            self.assertFalse(self.check(state))

    def test_button_of_another_account_is_left_alone(self):
        state = SimpleNamespace(state="unavailable", attributes={"restored": True})
        self.assertFalse(self.check(state, owner="other"))


if __name__ == "__main__":
    unittest.main()
