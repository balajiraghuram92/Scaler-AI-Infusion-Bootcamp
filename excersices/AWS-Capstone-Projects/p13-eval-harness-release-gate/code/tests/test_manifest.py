"""Release manifest: the version changes when, and only when, a part of the release changes."""
from app.eval.manifest import build_manifest, diff_manifests, fingerprint, pin_warnings


def manifest(**overrides):
    args = {
        "model_id": "claude-haiku-5-5",
        "prompts": {"rationale": "Write a short KYC rationale.", "judge": "Grade the rationale."},
        "config": {"max_attempts": 3, "thresholds": {"min_accuracy": 0.9}},
    }
    args.update(overrides)
    return build_manifest(args["model_id"], args["prompts"], args["config"])


def test_fingerprint_is_short_and_ignores_key_order():
    assert len(fingerprint({"a": 1, "b": 2})) == 12
    assert fingerprint({"a": 1, "b": 2}) == fingerprint({"b": 2, "a": 1})


def test_the_same_release_gives_the_same_version():
    assert manifest()["version"] == manifest()["version"]


def test_a_changed_prompt_changes_only_that_part():
    changed = manifest(prompts={"rationale": "Write a short KYC rationale, citing every rule.", "judge": "Grade the rationale."})
    assert diff_manifests(manifest(), changed) == ["prompt:rationale"]
    assert changed["version"] != manifest()["version"]


def test_a_changed_threshold_is_a_config_change():
    changed = manifest(config={"max_attempts": 3, "thresholds": {"min_accuracy": 0.95}})
    assert diff_manifests(manifest(), changed) == ["config"]


def test_a_moving_model_alias_gets_a_warning():
    assert pin_warnings("claude-latest")
    assert pin_warnings("claude-haiku-5-5") == []
