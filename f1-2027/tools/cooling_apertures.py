"""Does the cooling air the power unit needs fit through the openings the rules allow (C3.16)?

The CAD and CFD car has no cooling openings at all: the sidepods are closed.  This check sizes them from the engine
model's heat rejection, against the aperture areas of C3.16.9 (sidepod inlet, 80 000 mm2 per side) and the exits
C3.16.11-13 (louvres 200 000, centreline 30 000, rear "rocket" 100 000 mm2 per side).

    PYTHONPATH=. python tools/cooling_apertures.py
"""
from f1car.engine_design import design

INLET_MM2, EXITS_MM2 = 80_000, {"engine cover louvres (C3.16.11)": 200_000, "centreline slot (C3.16.12)": 30_000, "rear exit (C3.16.13)": 100_000}
RHO = 1.2


def main():
    out, _ = design()
    c = out["cooling"]
    m = c["cooling_air_kg_s"]
    print(f"heat to the radiators at full power: {c['to_radiators_kW']:.0f} kW -> cooling air {m:.2f} kg/s (both sides)")
    a_in = 2 * INLET_MM2 / 1e6
    print(f"\nlargest legal sidepod inlets: {a_in:.3f} m2 in total")
    for kmh in (120, 160, 200, 250, 300):
        v = kmh / 3.6
        need = m / (RHO * v)                      # stream tube area far ahead of the car
        ratio = need / a_in                       # share of the inlet's own area that the captured stream fills
        print(f"  {kmh:3d} km/h: captured stream {need * 1e4:5.0f} cm2 = {100 * ratio:3.0f} % of the largest legal inlet"
              f"{'   <- inlet too small even at full capture' if ratio > 1 else ''}")
    v = 200 / 3.6
    a_need = m / (RHO * v) / 0.7                  # an inlet in the front wheel wake sees about 70 % of car speed
    print(f"\ninlet needed at 200 km/h with onset air at 70 % of car speed: {a_need * 1e6 / 2:,.0f} mm2 per side "
          f"({100 * a_need / a_in:.0f} % of the limit)")
    a_out = 2 * sum(EXITS_MM2.values()) / 1e6
    v_exit = m / (1.06 * a_out)                   # air leaves about 40 C hotter, so less dense
    print(f"exits allowed: {a_out:.2f} m2 in total -> exit speed {v_exit:.0f} m/s if all were used ({100 * v_exit / v:.0f} % of car speed at 200 km/h)")
    a_rear = 2 * EXITS_MM2["rear exit (C3.16.13)"] / 1e6
    print(f"rear exits alone: {a_rear:.2f} m2 -> exit speed {m / (1.06 * a_rear):.0f} m/s ({100 * m / (1.06 * a_rear) / v:.0f} % of car speed at 200 km/h)")
    print(f"\nmomentum drag of the cooling air as the engine model counts it: CdA {c['cooling_drag_CdA']:.3f} (not in the CFD car, whose pods are closed)")


if __name__ == "__main__":
    main()
