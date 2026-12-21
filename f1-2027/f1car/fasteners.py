"""Metric fasteners: thread geometry, ISO 4762 socket-head cap screw dimensions,
property classes, and bolted-joint sizing (VDI 2230 style, simplified).

Thread geometry follows the ISO 68-1 basic profile; stress area per ISO 898-1.
"""
from dataclasses import dataclass
import math

#        pitch  head_dia head_h  hex  clearance hole (ISO 273 medium)
ISO4762 = {
    "M4":  (0.70,  7.0,  4.0,  3.0,  4.5),
    "M5":  (0.80,  8.5,  5.0,  4.0,  5.5),
    "M6":  (1.00, 10.0,  6.0,  5.0,  6.6),
    "M8":  (1.25, 13.0,  8.0,  6.0,  9.0),
    "M10": (1.50, 16.0, 10.0,  8.0, 11.0),
    "M12": (1.75, 18.0, 12.0, 10.0, 13.5),
    "M14": (2.00, 21.0, 14.0, 12.0, 15.5),
    "M16": (2.00, 24.0, 16.0, 14.0, 17.5),
}
#                 Rm [MPa]  Rp0.2 [MPa]   (ISO 898-1 nominal)
PROPERTY_CLASS = {"8.8": (800, 640), "10.9": (1000, 900), "12.9": (1200, 1080),
                  "Ti-6Al-4V": (1100, 1000)}       # aerospace titanium screw, solution treated and aged (typical minimum values)
#            density [g/mm3]  Young's modulus [MPa]  thread fatigue limit, stress amplitude [MPa]  highest service temperature [C]
MATERIAL = {"steel": (7.85e-3, 205e3, 55.0, 300), "Ti-6Al-4V": (4.43e-3, 114e3, 35.0, 300)}


@dataclass(frozen=True)
class Screw:
    size: str
    length: float
    cls: str = "12.9"

    @property
    def d(self): return float(self.size[1:])
    @property
    def pitch(self): return ISO4762[self.size][0]
    @property
    def head_dia(self): return ISO4762[self.size][1]
    @property
    def head_h(self): return ISO4762[self.size][2]
    @property
    def hex_af(self): return ISO4762[self.size][3]
    @property
    def clearance(self): return ISO4762[self.size][4]
    @property
    def d2(self): return self.d - 0.649519 * self.pitch          # pitch diameter
    @property
    def d3(self): return self.d - 1.226869 * self.pitch          # minor diameter
    @property
    def As(self): return math.pi / 4 * (self.d - 0.9382 * self.pitch) ** 2   # tensile stress area [mm2]
    @property
    def Rm(self): return PROPERTY_CLASS[self.cls][0]
    @property
    def Rp(self): return PROPERTY_CLASS[self.cls][1]

    @property
    def material(self): return "Ti-6Al-4V" if self.cls == "Ti-6Al-4V" else "steel"
    @property
    def E(self): return MATERIAL[self.material][1]
    @property
    def fatigue_limit(self): return MATERIAL[self.material][2]

    @property
    def mass_g(self):
        """Shank plus head, in the screw's own material."""
        return MATERIAL[self.material][0] * (math.pi / 4 * self.d**2 * self.length + math.pi / 4 * self.head_dia**2 * self.head_h * 0.85)

    def tensile_capacity(self): return self.Rm * self.As                     # [N]
    def shear_capacity(self): return 0.6 * self.Rm * self.As                 # threads in the shear plane

    def preload(self, utilisation=0.7): return utilisation * self.Rp * self.As

    def tightening_torque(self, preload=None, mu_thread=0.12, mu_head=0.12):
        """T = F (0.16 P + 0.58 d2 mu_G + Dkm/2 mu_K)  [N mm]"""
        F = self.preload() if preload is None else preload
        dkm = 0.5 * (self.head_dia + self.clearance)
        return F * (0.16 * self.pitch + 0.58 * self.d2 * mu_thread + 0.5 * dkm * mu_head)

    def strip_capacity(self, engagement, Rm_internal):
        """Internal-thread stripping load [N] for a given engaged length and insert strength."""
        return 0.6 * Rm_internal * math.pi * self.d * engagement * 0.75

    def solid(self):
        import cadquery as cq
        head = cq.Workplane("XY").circle(self.head_dia / 2).extrude(self.head_h)
        head = head.faces(">Z").workplane().polygon(6, self.hex_af / math.cos(math.pi / 6)).cutBlind(-0.5 * self.head_h * 1.2)
        shank = cq.Workplane("XY").circle(self.d / 2).extrude(-self.length)
        return head.union(shank).val()
