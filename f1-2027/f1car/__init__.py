"""AURORA-27: an open, regulation-driven 2027 Formula 1 car engineering model."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_regs():
    return yaml.safe_load((ROOT / "regs" / "regs_2027.yaml").read_text())


def load_car(path=None):
    return yaml.safe_load(Path(path or ROOT / "car" / "car.yaml").read_text())
