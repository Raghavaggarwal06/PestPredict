"""Public hosting entry point. Private local review cannot be enabled here."""

import os

os.environ["PESTPREDICT_HOSTED"] = "1"
os.environ["PESTPREDICT_PRIVATE_REVIEW"] = "0"

from pestpredict.ui import main  # noqa: E402

main()
