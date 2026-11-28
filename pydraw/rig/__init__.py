"""pydraw.rig (wave 15): figures built the way artists and animators build them - a 3D skeleton with proportion canons,
masses hung on it, posed from the verb with IK contacts, then projected. One rig, three outputs: the pixel canvas
(rig.person_px), the G-buffer (part ids + true normals + depth written with it), pydraw3d (rig.core.to_sdf).
core = shared with the animals lane (rig/creature*.py); human / poses / face / person_px = the people lane."""
import os


def knob(name, default="1"):
    """PYDRAW_EXP name=0 turns a rule off (name=1 on); read at call time"""
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    return ev.get(name, default) != "0"


def knobf(name, default):
    ev = dict(kv.split("=") for kv in os.environ.get("PYDRAW_EXP", "").split(",") if "=" in kv)
    try:
        return float(ev.get(name, default))
    except ValueError:
        return default
