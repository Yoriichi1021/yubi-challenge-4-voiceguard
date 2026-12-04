import shutil
from pathlib import Path

import pytest

from voiceguard import experiment


@pytest.fixture(scope="session")
def model_directory(tmp_path_factory):
    root = tmp_path_factory.mktemp("bootstrap")
    bank = Path("data/semantic/scenarios.tsv")
    (root / bank.parent).mkdir(parents=True)
    shutil.copyfile(bank, root / bank)
    with pytest.MonkeyPatch.context() as patch:
        patch.chdir(root)
        experiment.execute("train")
    return root / experiment.TRAINED
