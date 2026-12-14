"""Post-hoc compatibility replay of the already-locked policy, never model selection.

The preregistered WeedMap diagnostic deliberately used native input for every
model. Replay the validation-selected transfer model's actual locked GSD policy
as an explicitly post-hoc check. Preserve the native failure and primary tests.
"""

import json
from pathlib import Path
import torch
from pestpredict.expansion_models import load_research_checkpoint
from pestpredict.improvement_training import evaluate
from pestpredict.models import select_device
from pestpredict.multidata import fingerprint


def main():
    root = Path("research/improvement")
    out = root / "weedmap_locked_policy_replay.json"
    if out.exists():
        raise FileExistsError("Never overwrite the compatibility replay")
    lock = json.loads((root / "locked_models.json").read_text())
    name = lock["transfer_choice"]
    info = lock["models"][name]
    if fingerprint(info["path"]) != info["sha256"]:
        raise ValueError("Frozen checkpoint changed")
    rows = json.loads((root / "weedmap_retrospective_holdout.json").read_text())["records"]
    plan = dict(
        name=name,
        checkpoint_sha256=info["sha256"],
        policy=info["policy"],
        patch_size=info["patch_size"],
        threshold=0.5,
        gsd_rule="Original nominal sourceGSD/0.0025,already implemented and locked before primary testing;no factor fitting",
        scope="POST-HOC compatibility check prompted by native-policy failure. Not new blind evidence or model selection. WeedMap may share a site with PhenoBench training. Native failure and all primary results retained.",
        model_lock_sha256=fingerprint(root / "locked_models.json"),
        manifest_sha256=fingerprint(root / "weedmap_retrospective_holdout.json"),
    )
    (root / "weedmap_locked_policy_replay_plan.json").write_text(json.dumps(plan, indent=2))
    device = select_device("auto")
    torch.set_num_threads(4)
    model, _ = load_research_checkpoint(info["path"], device)
    result = evaluate(model, rows, device, info["patch_size"], info["policy"])
    result["plan"] = plan
    out.write_text(json.dumps(result, indent=2))
    print("Post-hoc locked-policy replay complete:", result["by_source"]["weedmap"], flush=True)


if __name__ == "__main__":
    main()
