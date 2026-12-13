"""Shared helpers: headless SDL and a throw-away data directory."""
import os
import shutil
import tempfile

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "1"


class TempData:
    def __enter__(self):
        self.dir = tempfile.mkdtemp(prefix="tuxotorpedo-test-")
        self.old = os.environ.get("TUXOTORPEDO_DATA_DIR")
        os.environ["TUXOTORPEDO_DATA_DIR"] = self.dir
        return self.dir

    def __exit__(self, *exc):
        if self.old is None:
            os.environ.pop("TUXOTORPEDO_DATA_DIR", None)
        else:
            os.environ["TUXOTORPEDO_DATA_DIR"] = self.old
        shutil.rmtree(self.dir, ignore_errors=True)
