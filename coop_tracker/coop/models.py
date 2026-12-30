"""Which model is used: the bundled one, or one uploaded in the web UI."""

import logging
import os
from pathlib import Path
from typing import Any

from .detector import Detector

log = logging.getLogger(__name__)
MAX_SIZE = 200 * 1024 * 1024


class ModelStore:
    def __init__(self, folder: Path) -> None:
        self._path = folder / "custom_model.onnx"
        self.upload = folder / "custom_model.upload"  # not used until it is installed
        self.failed = False  # an uploaded model exists but cannot be used

    def load(self) -> Detector:
        """Load the uploaded model, or the bundled one when there is none or it is broken."""
        self.upload.unlink(missing_ok=True)  # left over from an interrupted upload
        if self._path.exists():
            try:
                return Detector(model=self._path)
            except ValueError as e:
                self.failed = True
                log.error("The uploaded model cannot be used, using the default one: %s", e)
        return Detector()

    def install(self) -> Detector:
        """Start using the uploaded file. Raises ValueError and changes nothing if it is unusable."""
        detector = Detector(model=self.upload)
        os.replace(self.upload, self._path)
        self.failed = False
        return detector

    def reset(self) -> Detector:
        """Return to the bundled model and delete the uploaded one."""
        detector = Detector()
        self._path.unlink(missing_ok=True)
        self.failed = False
        return detector

    def status(self) -> dict[str, Any]:
        try:
            uploaded_at = self._path.stat().st_mtime
        except FileNotFoundError:
            uploaded_at = None
        return {"uploaded_at": uploaded_at, "failed": self.failed}
