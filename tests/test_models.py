from copy import deepcopy

from fluora_protocol.pa3.models import Effect, Pa3State, Parameter

from tests.test_fake_server import SNAPSHOT


def test_snapshot_projection() -> None:
    snapshot = deepcopy(SNAPSHOT)
    snapshot["payload"]["animations"] = [
        {"label": "Twinkle", "category": "*", "is_audio": False, "occasion": 0},
        {"label": "Leaf Swirl", "category": "fluora", "is_audio": False, "occasion": 0},
        {"label": "Mirage", "category": "*", "is_audio": False, "occasion": 0},
    ]
    snapshot["payload"]["engine"]["mode"]["v"] = 1
    snapshot["payload"]["engine"]["active_scene_index"]["v"] = 1
    snapshot["payload"]["engine"]["scenes"] = [
        {"label": "Party"},
        {"label": "Chill"},
    ]

    state = Pa3State.from_snapshot(snapshot)
    assert state.serial == "abc123"
    assert state.power.identifier == "power-id"
    assert state.brightness.identifier == "brightness-id"
    assert state.mode.identifier == "mode-id"
    assert state.current_effect == "Scene: Chill"
    assert state.manual_animation_index
    assert state.manual_animation_index.identifier == "animation-id"
    assert next(effect.index for effect in state.effects if effect.label == "Mirage") == 2
    assert state.scenes == ("Party", "Chill")


def test_snapshot_with_missing_animation_metadata() -> None:
    snapshot = deepcopy(SNAPSHOT)
    snapshot["payload"]["animations"] = [
        {"label": "Twinkle"},
        {"label": "Leaf Swirl", "is_audio": True, "occasion": 3},
        {"label": "Mirage", "category": "fluora"},
    ]

    state = Pa3State.from_snapshot(snapshot)

    assert state.effects == (
        Effect(0, "Twinkle", "", False, 0),
        Effect(1, "Leaf Swirl", "", True, 3),
        Effect(2, "Mirage", "fluora", False, 0),
    )
    assert state.current_effect == "Mirage"


def test_animation_parameters_are_keyed_by_label() -> None:
    snapshot = deepcopy(SNAPSHOT)
    assert Pa3State.from_snapshot(snapshot).animation_parameters == {}

    snapshot["payload"]["dashboard"] = {
        "parameters": [
            {"i": "density-id", "l": "density", "t": "float", "v": 0.1382},
            {"i": "color-id", "l": "color", "t": "float", "v": 0.2652},
            {"i": "no-label-id", "t": "float", "v": 0.5},
        ]
    }
    assert Pa3State.from_snapshot(snapshot).animation_parameters == {
        "density": Parameter("density-id", "float", 0.1382),
        "color": Parameter("color-id", "float", 0.2652),
    }
