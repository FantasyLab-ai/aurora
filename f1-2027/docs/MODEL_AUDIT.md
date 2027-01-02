# Model audit: what in the car has been checked against reality

Started 18 December 2026. The car was drawn from the rulebook with simple shapes. This file records, part by part,
whether each piece of the airflow model has been checked against something real (a published measurement or a real
car's dimensions) or is still an unverified guess. No design work should be done on a part until it has a row here
that is not "unverified".

Status: **verified** = compared with published data and within the stated error; **corrected** = was wrong, fixed,
then verified; **partly** = one aspect checked; **unverified** = never checked; **absent** = not in the model.

## The tool

| Item | Checked against | Result | Status |
|---|---|---|---|
| Solver on a bluff car shape (Ahmed body, two slant angles) | Published wind-tunnel drag | Drag within -9 % / +4 % | verified |
| Ground effect on a body with a 17 degree diffuser, three ride heights | Published wind-tunnel trend (figures quoted from memory, paper not in hand) | Lift coefficient 0.88 / 1.37 / 1.87, same trend | partly |
| Wing section in free air (NACA 0012, 5 and 10 degrees) | Standard published lift curve (0.55 and 1.07; from memory of well-established data) | Lift 0.48 at 5 degrees (-13 %) and 1.01 at 10 degrees (-6 %) with 160 cells along the chord; 0.47 with 80 cells; 0.58 (+6 %) with 320 cells and twice the cells per chord in the surrounding air. Steady, no wobble. So wing lift is within about 13 % either way, and the error depends on how finely the air around the wing is meshed more than on the surface. Drag not compared: the method gives pressure drag only | partly |
| Lap-time model | 2026 pole laps, ten circuits | Fitted to them (so not an independent check) | partly |
| Settling of full-car runs | Own history | 650 iterations is not enough since the tyre correction; 1250 used | corrected |
| Benchmark car's downforce (5.35) | 2026 pole laps, fitted together with tyre grip and drag | Weakly fixed: holding downforce at 3.0 / 4.0 / 5.35 / 6.0 fits the laps to 1.13 / 0.94 / 0.71 / 0.72 %; our gap then reads 6.9 / 9.1 / 12.0 / 13.5 %. A published 2017 design (PERRINN) has 3.6 | partly: the gap is somewhere between 7 and 13 % |
| Turbulence model (k-omega SST) on a whole F1 car | Ravelli 2019 (PERRINN car in OpenFOAM) | That study found k-omega SST separates too early on wings and diffuser: downforce 20 % low; Spalart-Allmaras within 7 %. Tested here: on the simple diffuser body the two models agree (1.17 against 1.22). On our car at 650 iterations (v37 against v35): total 1.24 against 1.16 (+7 %), floor 1.03 against 0.98, rear wing 0.56 both, drag equal, and the dead air around the body is still there. So the model is not the main cause; the shape is. k-omega SST kept for continuity | checked: about 7 % on the car |
| Body with an underbody diffuser near the ground (Jowsey and Passmore, 0.8 m body) | Wind-tunnel values as tabulated in Ravelli 2019 | Downforce coefficient 1.22 / 0.75 / 1.39 against 0.95 / 0.64 / 0.99 (13 deg at 36 mm, 7 deg at 36 mm, 13 deg at 28 mm): 17 to 40 % HIGH. Drag within 8 %. The experiment had a fixed floor with a 60 mm boundary layer, thicker than the gap; we move the ground, so reading high is expected and the size of that effect is not known. Trend with angle and height correct | partly: not under-reading; exact error unknown |
| Full car on a finer floor mesh (v38: floor surface and hull gap at 4 mm cells, 4.9 million cells) | Own paired run against v35 at 650 iterations | Total 1.06 against 1.16; floor underside +0.2 but floor top face -0.2; wings and wheels unchanged. The finer mesh does not uncover hidden downforce in the present shape. It also drew attention to a 2 mm slit between the sealed sidepod's underside and the floor's top face. Closing it (cv52, pod lowered to overlap the floor) changed nothing on the coarse mesh: total 1.02 against 1.03, floor top face -0.22 both. So the slit was untidy geometry, now fixed, but not the cause of the suction on the floor's top face, which is real exposed surface | checked: mesh under the floor is not hiding performance |
| Coarse mesh as a predictor of the standard mesh | Own paired runs | Ranks large effects; gains under about 0.5 point of gap not reliable | partly |

## The car, part by part

| Part | How it is drawn | Checked against | Status | Load carried (v31) |
|---|---|---|---|---|
| Tyres | Cylinders with 45 mm rounded shoulders | Isolated rotating wheel, wind tunnel (figures from memory): lift within 6 %, drag 17 % low | corrected (was square-edged: lift and drag 60-70 % high) | front -0.18, rear -0.26 |
| Wheel rims, hubs | Plain discs; no brake ducts, no covers, no rim detail | nothing | unverified | included above |
| Front wing | Two flaps on a main plane, thin cambered sections of my own definition | Tool's wing lift checked in free air only (within about 13 %); behaviour near the ground and our own section shapes unchecked, papers needed | unverified | +0.38 |
| Front wing endplate and footplate | Flat plate at 6 degrees; no footplate tunnel, no dive planes | nothing | unverified | included above |
| Rear wing | Two thin cambered elements in the legal box | nothing | unverified | +0.48 |
| Rear wing endplates, pylon | Flat plates | nothing | unverified | included above |
| Floor underside | Profile I defined: short mouth, long throat, parabolic diffuser | Own clean-air tests only | unverified | +0.84 |
| Floor boards behind the front wheel | Two diagonal vanes, almost entirely clipped away by the legal volume (0.4 of 17 litres used) | Found 18 Dec by measuring the part | effectively absent until now | - |
| Floor edge, diffuser fences, side walls | Thin plates in their legal volumes | nothing | unverified | included in floor |
| Nose, survival cell | Lofted superellipse sections | Rule volumes only | unverified | body total -0.27 |
| Sidepods | Lofted sections, sealed to the floor; inlets and outlets are solid | Radiators now fit inside (were through the skin and the chassis wall) | unverified | included in body |
| Engine cover, airbox | Low deck with a boat-tailed pod; airbox inlet is a solid face | Engine fits under it (bounding-box check) | unverified | included in body |
| Helmet | Plain 270 mm sphere | nothing | unverified | included in body |
| Halo | Bare 48 mm round tubes (real ones are faired) | nothing | unverified | included in body |
| Headrest and fairing | Loft behind the helmet | Read against rule C12.6.1; two millimetre-level corrections outstanding | partly | included in body |
| Suspension links | Elliptical sections 3:1, front angled 10 degrees nose down | Rule C3.17.3 limits | partly | included in body |
| Cooling flow | None: no air passes through the car | - | absent | - |
| Exhaust | Not in the model (the thin tube made runs unstable) | - | absent | - |
| Brake ducts, mirrors, cameras, antennas | Not drawn | - | absent | - |

## Root-cause checks: each wing alone against the same wing on the car (18 December)

Standard mesh, clean air, same ride height. ClA = downforce coefficient times area.

| Wing | Alone | On the car | Reading |
|---|---|---|---|
| Rear wing (27.5 degree flap) | 0.81 | 0.40 | The car ahead takes half. The wing is not the weak part; what feeds it is |
| Front wing as adopted (flaps 2 and 3 degrees) | 0.51 | 0.38 | Loses a quarter on the car |
| Front wing at the steepest legal flaps (12 and 20 degrees) | 1.45 | not run | The wing can carry nearly three times what we use. We keep it flat because the rear cannot match it: with loaded flaps the car had 71 % of its downforce on the front axle (v29) against a target of 44.5 % |

So the order of losses is: the rear of the car is weak, which caps the front wing, which caps the total. Raising rear
downforce is worth roughly double, because each unit gained at the rear lets the front wing be loaded to match.

### What takes the rear wing's air: part-removal diagnostics (coarse mesh, 18-19 December)

Not designs. Baseline cv46_base: rear wing 0.45, floor 0.98, body -0.34, total 1.03.

| Removed | Rear wing | Floor | Body | Reading |
|---|---|---|---|---|
| Driver, halo, headrest, roll hoop | 0.25 | 0.98 | -0.33 | Flawed: exposes the blunt front of the airbox pod. Says nothing about the driver |
| Front wheels | 0.24 | 1.08 | -0.51 | Floor gains 0.10; rear wing halves, unexplained |
| Sidepods | 0.51 | 0.58 | -0.08 | Pods carry 0.26 of body lift, but the floor loses 0.40 without their seal |
| Front wing | 0.44 | 0.79 | -0.35 | The front wing HELPS the floor by 0.20 on the current car |

Rear flap angle on the car (cv48): 27.5 degrees 0.45, 22 degrees 0.36, 16 degrees 0.26. Load rises steadily with angle,
so the flap is not stalled (I had suspected it was, from the underside suction falling 60 % on the car against 25 % for
the top-side pressure). The wing is already at the edge of its legal volume: more angle or camber on either element
fails the gate. What is left is the air reaching it. Measured on the standard mesh (v35): energy 0.54 and the air descending at
18 degrees in the box just ahead of the wing, against energy 1.00 and 8 degrees descending for the wing alone. What the
extra 10 degrees does to the wing's load is not established; every run now records this angle (`results/onset_<name>.json`).

### Front wing loading on the current car, and what the rear wing actually sees (coarse mesh, 19 December)

| Front flaps | Front wing | Floor | Rear wing | Body | Total | Front share | Energy at rear wing |
|---|---|---|---|---|---|---|---|
| 2 / 3 degrees (adopted) | 0.39 | 0.98 | 0.45 | -0.34 | 1.03 | 50 % | 0.56 |
| 7 / 12 degrees | 0.70 | 0.81 | 0.31 | -0.42 | 1.01 | 82 % | 0.35 |
| 12 / 20 degrees | 1.01 | 0.58 | 0.29 | -0.40 | 1.10 | 100 % | 0.32 |

Every unit the front wing gains is taken back from the floor and the rear wing. The rear wing's load matches its
clean-air load times the energy of the air reaching it: 0.81 x 0.56 = 0.45 (measured 0.45); 0.81 x 0.35 = 0.28
(measured 0.31). So the rear wing is limited by energy, not by its shape, and the two things that drain that energy are
the front wing's wake and a dead zone that grows around the tail of the sidepods and engine cover behind X = 2.2 m.

Sidepod tail shapes aimed at that dead zone (cv50, coarse): a longer, gentler tail gave energy 0.51, rear wing 0.43,
total 0.98; a pod top that falls early and low gave energy 0.55, rear wing 0.35, floor 1.03, total 0.95. Both worse
than the baseline (0.56, 0.45, 1.03). The pod tail is not the lever, or not in these forms.

Diffuser exit height on the car (cv51, coarse; adopted 240 mm, which is at the legal roof):

| Exit | Floor | Rear wing | Total | Energy at rear wing |
|---|---|---|---|---|
| 240 mm | 0.98 | 0.45 | 1.03 | 0.56 |
| 160 mm | 0.89 | 0.48 | 0.95 | 0.66 |
| 110 mm | 0.86 | 0.48 | 0.92 | 0.76 |

The diffuser is not stalled: a lower exit loses floor load, all under the central hull. A smaller diffuser leaves more
energy at the rear wing, but the wing barely gains (0.48 at energy 0.76, where the energy rule would give 0.62), so
energy alone does not set the wing's load; the direction of the air matters too. The rule holds only roughly.

### The body sits in dead air (19 December)

Side views of the adopted car on the standard mesh (`docs/img/side_v35_floor_legal.png`, from `tools/loss_map.py`) show
air with almost no energy above the engine cover from the roll hoop back, around and well above the sidepods, and
behind them down to the rear wheels. The rear wing sits on the top edge of that region. The loss map puts the largest
single rise in energy deficit between X = 1.2 and 1.8 m (sidepod front face, cockpit, halo, helmet).

| Diagnostic (coarse) | Energy at rear wing | Rear wing | Floor | Body | Drag | Total |
|---|---|---|---|---|---|---|
| Baseline | 0.56 | 0.45 | 0.98 | -0.34 | 1.09 | 1.03 |
| Sidepod with a tapered nose | 0.77 | 0.51 | 0.84 | -0.43 | 1.07 | 0.81 |
| No driver, no halo | 0.60 | 0.35 | 1.02 | -0.33 | 1.07 | 0.97 |

With the pod nose the air reaching the rear is much cleaner, but the floor's underside loses 0.30 evenly along its
whole length while its top face improves. Reading, not yet confirmed: today's floor is helped by the low pressure of
the car's own wake at the diffuser exit, so cleaning the wake takes that away. The rear wing's load does not follow the
energy figure reliably from run to run (0.35 at 0.60, 0.51 at 0.77, 0.48 at 0.76), so that single number is a rough
guide only. The standard-mesh run v36 checks the pod-nose result.

Standard-mesh check of the pod nose (v36, 650 iterations, against v35 at 650 iterations): rear wing 0.56 -> 0.66,
floor 0.98 -> 0.82, body -0.33 -> -0.38, total 1.16 -> 1.02, front share 42 % -> 38 %, energy at the rear wing 0.76.
Same direction as the coarse mesh. Not a candidate on its own.

The "wake pumps the diffuser" reading is wrong: pressure at the diffuser exit is slightly LOWER with the clean pod
(Cp -0.29 against -0.24). What changes is the air under the floor. Mid-floor, v35: speed 0.93 of car speed, static Cp
-0.40, so energy 0.47. v36: speed 1.01, Cp -0.32, energy 0.70. The floor in v35 gets part of its suction from running
in air that has already lost half its energy, not from speeding the air up. In both cases the air under the floor moves
at about car speed; a working ground-effect floor needs it well above that. That speed is the number to chase.

### Clean-flow concept (from 19 December; coarse mesh)

A second concept alongside v35: tapered sidepod nose so the rear of the car runs in cleaner air, then re-tune.

| Step | Front wing | Floor | Rear wing | Body | Total | Front share |
|---|---|---|---|---|---|---|
| v35 car, for reference | 0.39 | 0.98 | 0.45 | -0.34 | 1.03 | 50 % |
| Pod nose | 0.40 | 0.84 | 0.51 | -0.43 | 0.81 | |
| + rear ride height 60 mm | 0.42 | 0.82 | 0.55 | -0.43 | 0.87 | 53 % |
| + front flaps 7 / 12 degrees (rear at 45 mm) | 0.71 | 0.67 | 0.46 | -0.45 | 0.93 | 80 % |
| + both | 0.75 | 0.66 | 0.55 | -0.43 | 1.04 | 76 % |
| + both + outer floor edge raised to 150 mm | 0.75 | 0.70 | 0.53 | -0.41 | 1.09 | 73 % |
| + both + taller central mouth | 0.75 | 0.76 | 0.53 | -0.48 | 1.08 | 75 % |
| + both + edge + mouth | 0.75 | 0.72 | 0.50 | -0.48 | 1.02 | 76 % |


Balance sweep on the clean car with the taller mouth (rear at 60 mm):

| Front flaps | Front wing | Floor | Rear wing | Total | Front share |
|---|---|---|---|---|---|
| 7 / 12 degrees | 0.75 | 0.76 | 0.53 | 1.08 | 75 % |
| 4.5 / 7.5 degrees | 0.58 | 0.82 | 0.52 | 0.95 | 66 % |
| 2 / 3 degrees | 0.42 | 0.90 | 0.53 | 0.88 | 53 % |

At a usable balance the clean car makes 0.88 against the v35 shape's 1.03. It is not better. Against v35 at the same
flaps it has more rear wing (+0.08) but less floor (-0.08) and 0.13 more body lift, most of it on the underside of the
new pod nose. The clean-flow concept is parked, with its results kept; v35 remains the reference.

Rear wing legal box re-read against Appendix section 30: 465 mm long and 135 mm tall (X = XR + 165 to 630, Z = 745 to
880, trimmed inboard). Our construction matches. A 2027 rear wing is confined to that shallow box, so the wing we draw
(0.81 alone) is near what the box allows; the 2017 PERRINN wing (about 1.0, flap angles of 42 to 72 degrees) is not a
fair target for it.

A raised mouth recovers part of the floor (up to +0.11) once the front wing is sending air upwards; the same raised edge
lost 0.21 behind a flat wing. The two forms do not add up. All of these carry far too much on the front axle.

On the clean car, loading the front wing is worth +0.12 to +0.18 net; on the v35 car it was worth nothing. The rear
wing now holds its load when the front is loaded. The floor is the part that pays (0.84 -> 0.66), and the balance is
far too far forward. The loss map shows the loaded wing adds almost no extra energy deficit ahead of the floor, so the
floor's loss is the wing turning the air upwards past the floor's mouth, not dirtying it.

### Front wheel wake and combinations (coarse mesh, 20 December)

Air energy at the outer floor mouth now recorded for every run (`results/onset_<name>.json`; 1 = clean). Coarse
baseline e0: total 1.02, floor 1.00, rear wing 0.46, outer mouth 0.57 (the standard mesh reads 0.35 for the same car,
so compare coarse with coarse only).

| Change | Floor | Rear wing | Total | Outer mouth |
|---|---|---|---|---|
| Endplate 9 deg (from 6) | 0.95 | 0.47 | 0.98 | 0.50 |
| Endplate 11 deg | 0.95 | 0.49 | 0.99 | 0.49 |
| Endplate 2 deg | 0.92 | 0.39 | 0.86 | 0.53 |
| Steeper floor-board slats | 1.01 | 0.46 | 1.03 | 0.57 |
| Mild sidepod taper | 0.93 | 0.49 | 0.89 | 0.59 |
| Steeper slats + rear 50 mm | 0.96 | 0.47 | 1.01 | 0.56 |
| Steeper slats + front 15 mm | 0.96 | 0.42 | 0.98 | 0.53 |

None better. The 6 degree endplate is at its optimum, the flat pod front is doing real work for the floor, and the
simple shape settings do not move the front wheel wake. One-at-a-time changes from v35 have now run out; the next
step is a designed experiment (`tools/doe_floor.py`) that changes four factors together to find interactions.

### Designed experiment on the adopted car (coarse mesh, 20 December; `tools/doe_floor.py`)

Half-fraction of a two-level factorial in four factors (8 runs) plus a centre point. Effects are high minus low.

| Effect on | Throat 0 -> 20 mm | Diffuser exit 180 -> 240 | Rear ride 45 -> 60 | Front flaps 2/3 -> 5/8 deg |
|---|---|---|---|---|
| Total | -0.03 | +0.03 | -0.04 | +0.07 |
| Floor | +0.09 | +0.06 | -0.11 | -0.08 |
| Front wing | 0 | 0 | +0.03 | +0.14 |
| Rear wing | -0.06 | -0.03 | +0.02 | -0.01 |
| Body | -0.05 | 0 | +0.02 | -0.01 |

Two-factor interactions are all 0.013 or smaller, so on this car the four factors act nearly independently. The best
corner (throat 0, exit 240, rear 45, flaps 5/8) made 1.11 against 1.02 for the adopted settings, with 61 % on the
front axle. A raised throat helps the floor (+0.09) but costs the rear wing and body as much. Raising the rear costs
the floor 0.11 every time. Balancing runs (g1-g3) follow.

### Second designed experiment, around the lead (coarse mesh, 21 December)

Factors: A front flap angle at the centre 30 / 60 % of the tip; B floor-board slats adopted / steeper; C throat 0 / 10 mm;
D front ride 20 / 25 mm. Effects on total: A -0.03, B -0.03, C -0.05, D -0.11; interactions up to 0.035. Every factor
is best at its current setting, so the adopted car sits at the optimum of these four. Front ride at 25 mm costs the
rear wing 0.07 and the floor 0.06.

Floor follow-up: carrying the flat throat to X = 2200 with the diffuser starting there gave 1.10 on the coarse mesh,
but about half of that came from a slit it opened under the lower engine cover (air leaking into the diffuser). With
the slit sealed: 1.06 against 1.03 for the adopted car. On the standard mesh (v40, 650 iterations) it lost: total 1.09 against 1.17 for v39b at the same stage, the floor 0.90 against 0.97. Not adopted. The coarse mesh's +0.03 was within its noise. A seal-free version of
v39 diverged on the standard mesh at the slit.

Adopted 21 December: v39b, front flaps 4 / 5.5 degrees (from 2 / 3). Standard mesh, settled: total 0.95 -> 1.03,
drag 0.96 -> 0.95, front share 54 -> 57 %. Gap 12.88 -> 12.70 %.

### Third designed experiment, rear end (coarse mesh, 21 December)

| Effect on | Diffuser fences off | Diffuser side wall off | Rear flap 27.5 -> 25 deg | Rear ride 45 -> 50 mm |
|---|---|---|---|---|
| Total | -0.07 | -0.04 | -0.02 | -0.05 |
| Floor | -0.07 | -0.04 | +0.00 | -0.04 |
| Rear wing | +0.01 | +0.02 | -0.03 | -0.01 |
| Front share | +1.8 pts | +0.4 pts | +2.0 pts | +4.6 pts |

Every change is worse than the adopted settings; none moves the balance rearwards without losing more load. After three
designed experiments the adopted car (v39b) is at the optimum of every setting the car definition exposes: throat,
diffuser exit, rear ride, front and rear flap angles, flap loading across the span, slats, front ride, fences and side
wall. Further gains need new shapes, not new settings. First of those, a sidepod undercut, lost heavily: 0.77 (deep, 150-165 mm) and 0.85 (80-100 mm) against 1.03. The floor's underside lost 0.2-0.3 and its top face more suction, while the body gained 0.2. Our floor relies on the sealed pod; real cars' undercuts work with floor-edge devices we do not have. Next: slots in the floor ahead of the rear tyre (s1, s2). Slots gave +0.01 (14 mm) and +0.03 (25 mm) on the coarse mesh, but tied on the standard mesh (v41: 1.16 against 1.17 for v39b at 650 iterations). Second coarse gain of about 0.03 that did not survive the standard mesh (after v40): the bar for a standard run is raised to 0.05 on the coarse mesh.

### New shapes tried on the adopted car (coarse mesh unless stated, 21 December)

Reference 1.032 at 57 % front.

| Shape | Total | Front share | Standard mesh |
|---|---|---|---|
| Sidepod undercut, deep / medium | 0.77 / 0.85 | 57 % | |
| Floor-corner slots 14 / 25 / 35 / 50 mm | 1.04 / 1.06 / 1.07 / 1.08 | 56 % | 25 mm: tie (v41, 1.16 against 1.17 at 650) |
| Front endplate turning vanes | 1.01 | 55 % | |
| Front endplate footplate | 1.04 | 57 % | |
| Vanes + footplate | diverged | | |
| Nose underside raised 20-55 mm / half that / 65-85 mm | 1.04 / 1.06 / 0.84 | 55 / 55 / 62 % | |
| Slots 50 mm + footplate | 1.05 | 58 % | |
| Raised nose + slots 50 mm | 1.06 | 55 % | worse (v42, 1.08 at 48 % against 1.17 at 47 % at 650) |

Three coarse gains of 0.03-0.04 have now failed on the standard mesh (v40, v41, v42). Gains of that size on the coarse
mesh are not real. With every exposed setting at its optimum and these shapes exhausted, the car stays at v39b
(12.70 %). What is left needs either a reference geometry with known loads or a mesh fine enough for vortex devices.

## Rules: what the legality gate does and does not check

The automated gate checks that every part lies inside its legal reference volume, and that the wing profiles do
(with a thickness margin). It does **not** check the other requirements the articles place on surfaces: minimum
radii, which way a surface must face, minimum angles, how many separate sections a part may have, visibility from
above or below. Those have been read by hand for a few parts only.

| Article | Requirement | Our car | Status |
|---|---|---|---|
| C3.5.5 c (floor board) | Rearward of X = 825, side-visible surfaces must face rearwards and run at 15 degrees or more to the X axis | The vane stub adopted since v23 faces forwards: it breaks this rule. The slatted boards (v33) have their outer edge cut at 15.3 degrees to comply; whether a slat's upper face counts as "visible from the side" is my reading, not a ruling | found 18 Dec; fix in v33 |
| C3.5.5 b, d (floor board) | At most three sections in any plane; no concave radius under 100 mm | Three flat slats | read by hand, complies |
| C12.6.1 (headrest) | Rear padding 260-380 mm wide, 75-90 mm thick, first contact for the helmet; nothing may hide the helmet from above | Fairing now 260-262 mm wide (corrected 18 Dec); depth still 55 mm against 75: one correction outstanding | partly |
| C3.17.3 (suspension fairings) | Aspect ratio at most 3.5, incidence 0-10 degrees nose down at the front | 3:1, 10 degrees | read by hand, complies |
| C3.10 / C3.11 (wings) | Profiles inside their volumes, slot gaps, overlaps | Volumes and gaps checked by the gate and the report | verified |
| C3.5.9 a (diffuser fences) | All fence bodywork inside one 450 x 40 x 200 mm cuboid | The two fences spanned 70 mm across the car since they were first drawn: a breach. Moved to span 40 mm (`tools/floor_rules.py`) | found 18 Dec; fixed. v35: total 0.95, gap 12.88 % (v33 on the same averaging window: 0.92) |
| C3.5.12 q (floor assembly) | Seen from behind, the floor must hide the leading-edge device | Our vane stood up to 70 mm above a flat outer floor and 29 % of it was buried in the floor: a breach, and a sign the outer floor edge is the wrong shape. Vane removed; the legal volume lets the outer floor's leading edge rise to Z = 175, which ours does not use | found 18 Dec; vane removed (v35, no loss). Raised edge screened on the coarse mesh (cv46): a plain ramp LOSES downforce, total 1.03 -> 0.94 at 110 mm and 0.82 at 150 mm, floor underside and body both worse. A bare scoop is not what the real cars run; they pair the raised edge with turning vanes. Three vanes angled 14 degrees outboard under the ramp were then screened (cv47): no better. Not adopted; outer floor stays flat |
| C3.5.8 (floor winglet) | Must be fitted; built from an FIA-supplied surface | Absent. The surface comes from the FIA CAD portal, which is not public | absent, cannot be modelled |
| C3.5.4 g (main floor) | No radius under 25 mm | Two sharp kinks (5 and 9 degrees) in the tunnel profile, and sharp edges generally; too small for the CFD mesh to see | not modelled |
| C3.5.1 b, C3.5.2 b, C3.5.4 f, C3.5.12 o, p, r | Floor must cover or coincide with FIA reference surfaces | Reference surfaces are not public | cannot be checked |
| C3.5.6 (bib), C3.5.11 (IR sensor) | Optional parts | Not fitted | n/a |
| C3.8.1 a.ii (sidepod) | More than 50 mm from the floor board | 79 mm | measured, complies |
| C3.8.1 b (sidepod) | No convex radius under 50 mm | 87 mm at the widest station; 44 and 24 mm over the last 0.5 m where the pod tapers into the engine cover; the pod's front face is a flat cap with a sharp edge (there is no cooling inlet) | partly: tail and front face do not comply |
| C3.8.2 d, e (engine cover) | Convex radius at least 75 mm, concave at least 50 mm | The airbox pod meets the low deck in a sharp inside corner; needs a 50 mm blend | does not comply in detail |
| C3.9.2 (tailpipe) | Exit at XR + 390 to 400, bore 90-130 mm, wall within 3 mm of the bore, last 150 mm straight at 0-2.5 degrees tail up | Was 88 mm bore, 4 mm wall, exit at XR + 380: three small breaches. Redrawn: 92 mm bore, 2.5 mm wall, exit at XR + 395, 1.5 degrees | found 18 Dec; fixed (not in the CFD model) |
| C3.7.6 (driver cooling) | Optional duct | Not fitted | n/a |
| C3.7.1-3 (nose, chassis) | Tangent-continuous surfaces with minimum radii; must cover FIA reference surfaces | Smooth lofts; radii not measured; reference surfaces not public | unverified |
| C3.6 (plank) | 10 mm plank with its upper face at Z = 0, to the FIA plank outline; three 34 mm holes; skids | Plank is built from the published outline, 10 mm thick below Z = 0, and is in the CFD model. Holes and skids not drawn (no aerodynamic effect) | complies in outline; holes and skids absent |
| C3.14-C3.15 (wheel bodywork) | Brake drum to an FIA-supplied surface; scoop (brake cooling inlet) and rear lip must be fitted; deflectors optional | Each wheel is a tyre on a closed rim cylinder, which stands in for the drum. No scoops, lips or deflectors. Drum surface is not public | absent: scoops and lips. Drum cannot be checked |
| C3.10.6 f (front wing endplate) | At least 10 mm thick where visible from the side | Was 8 mm since first drawn: a breach. Now 10 mm | found 21 Dec; fixed |
| C3.10.3, C3.10.4 (front wing footplates) | Outboard and inboard footplates are part of the endplate assembly | Absent. Their volumes are FIA CAD files, not public. A footplate inside the endplate body volume was screened (no gain) | absent |
| C3.10.7 (front wing pylons) | Pylons inside RV-FW-PYLON, section area up to 6000 mm2, up to 35 mm thick | Absent: the wing is not connected to the nose in the model. The volume is not public | absent |
| C3.10.1 b, c, k (front wing profiles) | Up to three elements, gaps 5-15 mm | Three elements, 14 mm gaps | complies |
| C3.11.4 (rear wing pylon) | Section area in any horizontal plane up to 5000 mm2, under 25 mm thick | 12 mm thick; largest section 4970 mm2 per pylon. Complies if the limit is per side, as bodywork is defined for one side and mirrored; it would not if it meant both pylons together | complies on my reading |
| C3.7.5 (mirrors) | Mirror each side | Body added inside its legal volume with a plate for the inner stay (stay volumes not public). Coarse check a2: drag +0.014, downforce unchanged (1.045 against 1.037). In the car definition from 21 Dec; the standard-mesh anchor v39b predates it | added 21 Dec |
| C12.6.1 (headrest depth) | Padding 75-90 mm thick | Deepened from 55 to 77 mm, 8 mm from the helmet. Coarse check a1: stable, loads unchanged (1.037 against 1.032) | fixed 21 Dec |
| C3.12.1, 3-5 (final assembly) | Bodywork groups trimmed to each other; fillets optional, at most 50 / 25 / 10 mm | Groups are joined with sharp intersections and no fillets (allowed, though a real car fillets its junctions to keep the flow attached) | complies on reading |
| C3.12.2 b (one intersection curve between upper body and floor) | No more than one curve per side | `tools/assembly_rules.py` found three separate regions. Fixed in two steps: the lower engine cover is sunk 7 mm into the floor skin, and a 25 mm sill fills the groove between engine cover and sidepod at floor level. Now one region per side. Quick mesh s4: 1.03 against 1.05 (inside the scatter); a 70 mm sill cost 0.08. The standard-mesh anchor v43 predates the sill | fixed 22 Dec |
| C3.12.2 d (no engine cover visible from below) | Engine cover hidden by the floor | Both engine cover parts hidden in every column tested (345 columns). For information, the sidepod's tail overhangs the floor at X 2935-3235 (21 of 278 columns), where the floor narrows ahead of the rear wheel; the rule names the engine cover only | complies |
| C3.13 (other permitted bodywork) | Windscreen, antennae and pitot tubes, halo fairing, slip sensor; ducts and heat exchangers must not be visible from outside | None of these are modelled. All optional except that hidden ducts and radiators must exist on a real car | absent (optional parts) |
| C3.16.9 (sidepod inlet) | One inlet per side, at most 80 000 mm2, above Z = 275 | The car has no inlet: the pods are closed. `tools/cooling_apertures.py`: the power unit sends 239 kW to the radiators and needs 4.0 kg/s of air; at 200 km/h in air slowed to 70 % of car speed that is 43 000 mm2 per side, 54 % of the limit, so a legal inlet is large enough | absent; sized |
| C3.16.11-13 (cooling exits) | Louvres 200 000, centreline slot 30 000, rear exit 100 000 mm2 per side | No exits. The rear exits alone would pass the air at 19 m/s (a third of car speed at 200 km/h); using the louvres as well drops that to 6 m/s | absent; sized |
| Cooling flow in the aerodynamic model | - | The CFD car neither swallows nor exhausts cooling air. The engine model counts its drag as CdA 0.036; the effect on the pod and on the rear wing (hot, slow air released ahead of it) is not modelled. Opening the pods is a geometry change for a later standard-mesh run | not modelled |
| C3.16.1-8, 14-20 (small apertures: nose, driver cooling, brake scoops, floor, tail) | Small openings with their own boxes and areas | None modelled; brake scoops depend on wheel bodywork whose reference shapes are not public | absent |

### Floor-to-chassis joint (21 Dec)

`python -m f1car.joints.floor_mounts`. The register used to divide the floor's design load evenly over 16 screws. The detailed joint takes the measured distribution of load along the floor (CFD strips of the adopted car), scales it to the design target (2.5 at 340 km/h x 1.5 = 20.5 kN) and carries each 200 mm strip on a centre row, a side row and three stays per side (5 mm rods, the most C3.5.14 allows).

| Result | Value |
|---|---|
| Screws | 50 x M5 x 16 titanium (M4 passes the numbers but is too small for a fastener undone every session) |
| Most loaded screw | 0.88 kN at X = 1.3 m, twice the average of 0.41 kN, because the floor's load is concentrated at the front |
| Thread fatigue reserve | 2.8 with stays, 1.9 without |
| Pull-through of the floor pad | 6.7 |
| Stay tension | 2.0 / 0.7 / 0.2 kN front to rear; rod reserve 8.9 |
| Outer edge deflection | 4.3 mm with stays, 5.2 mm without (our limit 5 mm; 10 mm skin alone, no ribs) |

What this does not cover: the floor's own bending strength, flutter of the edge, and kerb strikes.

### Wheel centre-lock joint (21 Dec)

`python -m f1car.joints.wheel_joint`. One M60 x 2 fastener per wheel (C10.9.1), titanium hollow axle, aluminium nut, 12 titanium drive pegs, loads are the limit wheel loads x 1.5.

| Check | Front | Rear |
|---|---|---|
| Clamp load (1.2 x the load at which cornering opens the seat edge) | 344 kN | 372 kN |
| Tightening torque (wheel gun taken as 4000 N m) | 2141 N m, reserve 1.87 | 2316 N m, reserve 1.73 |
| Axle thread section / nut thread stripping | 2.46 / 2.55 | 2.27 / 2.36 |
| Drive pegs: shear / bearing on the magnesium wheel (friction ignored, half the pegs sharing) | 2.15 / 1.42 | 2.93 / 1.94 |
| C10.9.4 retention: 20 kN axial / 300 N m unwinding | 3.11 / 2.78 | same |

Lowest reserve: peg bearing on the front wheel under braking (1.42). Not covered: thread handedness left to right, axle bending between the bearings, heat from the brake soaking into the nut, and the visual indicator of C10.9.5. The wheel gun figure and the friction value 0.08 are assumptions.

### Re-based anchor: v43 (21 Dec)

Standard mesh, 1250 iterations, averaged over the last 600. The car as the rule audit left it (mirrors, 77 mm headrest, 10 mm front endplates) against v39b without those parts.

| | v39b | v43 |
|---|---|---|
| Front wing | 0.451 | 0.448 |
| Floor | 0.932 | 0.895 |
| Rear wing | 0.424 | 0.409 |
| Body | -0.371 | -0.383 |
| Total downforce / drag | 1.026 / 0.954 | 0.957 / 0.950 |
| Front share | 57 % | 58 % |
| Gap to benchmark | 12.70 % | 12.98 % |

The difference (0.07) is about the size of the run-to-run scatter of these averages (standard deviation of the samples 0.09 to 0.11), so it cannot be pinned on any one part; the quick-mesh checks of the same parts showed no loss. v43 is adopted as the anchor because it is the car as defined.

### Smooth body and groove fill, quick mesh (22 Dec)

Reference s0 = the adopted car on the quick mesh. Scatter of these runs is about 0.03 to 0.05.

| Run | Change | Front wing | Floor | Rear wing | Body | Total | Drag | Energy of air reaching the rear wing |
|---|---|---|---|---|---|---|---|---|
| s0 | reference | 0.464 | 0.980 | 0.433 | -0.383 | 1.050 | 1.084 | 0.62 |
| s1 | whole body drawn as smooth curves | 0.466 | 0.966 | 0.338 | -0.383 | 0.937 | 1.073 | 0.46 |
| s3 | smooth nose, chassis and sidepods; engine cover as drawn | 0.464 | 0.977 | 0.338 | -0.394 | 0.933 | 1.076 | 0.48 |
| s2 | 70 mm sill between engine cover and sidepod (one body-to-floor curve) | 0.465 | 1.061 | 0.424 | -0.517 | 0.969 | 1.071 | 0.56 |

- Smoothing loses 0.11, all at the rear wing, and the loss is the same with the engine cover left alone. So it comes from the front half: the smooth curves make the nose, chassis and sidepods 1 to 2 % fuller between their stations and the air reaching the rear wing has a quarter less energy. Which of the three does it is not yet separated. Not adopted.
- The 70 mm sill moves 0.08 from "body" to "floor" in the bookkeeping (it covers floor top surface) and costs a further 0.08 net. A 25 mm sill (s4) reads 1.026 total, drag 1.076: 0.02 below the reference, inside the scatter, and still gives one body-to-floor region. Adopted.

### Front wing-to-nose joint (22 Dec)

`python -m f1car.joints.front_wing_mount`. The wing hangs from the nose, so its downforce is carried by the screws in tension every lap. Design load 11.9 kN (wing capability 1.45 at 340 km/h x 1.5); 10.1 kN on one pylon with a 60 / 40 split across the car.

| Result | Value |
|---|---|
| Screws | 4 x M6 x 22 titanium per pylon, 14.5 N m (M5 titanium failed thread fatigue at 1.33; M5 steel passes but is heavier) |
| Worst screw | 4.13 kN, uneven load with one screw missing; static reserve 5.3, separation 3.4 |
| Thread fatigue | 1.77 |
| Insert pull-out / washer crush | 2.55 / 1.40 |

The lowest reserve is again the laminate crushing under the washer, as on the rear wing. The wing's drag (0.14) and the pylon spacing are estimates; the pylons themselves are not in the CAD because their FIA reference shapes are not public.

## Order of work

Largest unverified loads first:

1. **Front wing**: a single element and a two-element wing in ground effect against published wind-tunnel data
   (Zerihan and Zhang), then our wing's sections against that.
2. **Wheels in place**: rim and hub detail, and the wheel's wake behind a wing, against published data.
3. **Rear wing**: two-element high-lift section against published data.
4. **Diffuser**: obtain the paper for the ground-effect body and replace the from-memory figures.
5. **Helmet and halo**: faired halo section and a real helmet shape.
6. **Cooling**: let air through the sidepods and airbox.

Each check gets a row in the first table with its numbers.

## Blocked: papers needed

The reference data for items 1 and 4 sits in papers that the University of Southampton repository will not serve to
an automated reader (it answers 401 / 403; this is the site's refusal, not a network block). They need to be
downloaded by a person and uploaded to the session:

- Zerihan and Zhang, "Aerodynamics of a single element wing in ground effect", Journal of Aircraft 37 (6), 2000
  (repository entry eprints.soton.ac.uk/21339), and the two-element follow-up by the same authors.
- The diffuser-in-ground-effect paper used for the ground-effect check (Senior and Zhang / Ruhrmann and Zhang),
  whose figures are so far quoted from memory.

Until then the wing check falls back on a wing section in free air against the standard published NACA 0012 data,
which tests how well this mesh and solver predict a wing's lift and drag but not its behaviour near the ground.

## Which body part the rear wing is sensitive to (quick mesh, 22 Dec)

All five runs carry the 25 mm sill, so the reference is s4_groove25 (total 1.026, rear wing 0.436, onset energy 0.55). Quick-mesh scatter is 0.03-0.05.

| run | change | total ClA | rear wing | floor | onset energy |
|---|---|---|---|---|---|
| s4_groove25 | reference | 1.026 | 0.436 | 1.073 | 0.55 |
| s5_smooth_pods | sidepods smoothed | 1.047 | 0.445 | 1.083 | 0.59 |
| s6_smooth_nose | nose smoothed | 1.022 | 0.433 | 1.065 | 0.62 |
| s7_smooth_chassis | chassis smoothed | 0.960 | 0.357 | 1.115 | 0.42 |
| s8_slim_pods | sidepods 8 % narrower | 1.053 | 0.463 | 1.063 | 0.60 |
| s9_low_pods | sidepods 6 % lower | 1.010 | 0.448 | 1.041 | 0.53 |

Finding: the smoothing loss comes from the chassis alone (rear wing -0.08, onset energy 0.55 -> 0.42). Nose and sidepod smoothing are neutral. Slimmer sidepods lift the rear wing by 0.027, inside scatter, not adopted on this evidence. Follow-up: s10-s12 lower / narrow the chassis shoulders behind the cockpit (`body.tub_stations` screening switch) to see whether the opposite change gains.

Follow-up (22 Dec, quick mesh, reference s4_groove25 1.026):

| run | change | total ClA | rear wing | floor | note |
|---|---|---|---|---|---|
| s10_tub_low | chassis shoulders 30 mm lower | 0.980 | 0.439 | 1.032 | rear wing unchanged, floor -0.04; not adopted |
| s11_tub_narrow | chassis 20 mm narrower each side | - | - | - | solve diverged (narrow channel between chassis and sidepod); no reading |
| s12_tub_low_slim_pods | lower shoulders + 8 % narrower pods | 0.963 | 0.420 | 1.031 | not adopted |

Conclusion: the rear wing is hurt by a fuller chassis but not helped by a slimmer one; the drawn chassis is at or near the local best on this mesh. `body.tub_stations` stays as a screening switch only.

## Wheel centre-lock joint: open items closed (22 Dec)

`python -m f1car.joints.wheel_joint`. Four items that were listed as open are now checked; two changed the design.

| item | finding | action |
|---|---|---|
| turns to seat | M60 x 2 with 28 mm engagement needed 14 turns, not credible for a pit stop | thread changed to M60 x 5, 22.5 mm engagement: 4.5 turns; axle bore 46 -> 44 mm to keep the thread section (reserve 1.99 / 1.84) |
| brake heat | magnesium wheel centre expands 3 x more than the titanium axle: hub 110 K hotter added 147 kN of clamp (nut thread reserve 0.97) and a hot-fitted wheel cooling lost its clamp (0.69 x the seat-opening load) | dished nut flange, 0.5 mm deflection at full clamp: gain falls to 45 kN, hot reserves axle 1.64, nut thread 1.35, seat 2.92; cooling keeps 1.04 x |
| axle bending | at the outer bearing seat (72 mm diameter): static reserve with clamp 2.18 / 2.02; rotating-bending fatigue 2.70 / 2.50 at 60 % of the limit moment, treated as endless life | none |
| thread hand | right-hand on the left of the car, left-hand on the right (paddock convention). Nut inertia under peak braking is 0.16 N m against 15 N m ratchet prevailing torque, so the retention, not the hand, holds the nut | recorded |
| C10.9.1 | nut 96 mm diameter x 62 mm long against limits 105 x 75 | complies |
| C10.9.5 | a nut short of its seat stands further outboard: it holds the pawls down and covers a 4 mm green band on the axle nose (the earlier description had the band the wrong way round) | checked 24 Dec: the nut turns 50-54 degrees (0.70-0.75 mm) from first contact to full clamp; the indicator shows home only within 0.40 mm (29 degrees), so an unseated or cross-threaded nut can never show home, but a nut at 43-47 % of design clamp can (the seat opens below 83 %). The indicator proves seating and retention, not clamp; clamp relies on the wheel gun's torque-and-angle record. A step tight enough to prove clamp (0.12 mm) is smaller than the aluminium nut's heat growth (0.16 mm). Not drawn in CAD |

Assumptions not from published data: hub temperature rise 110 K, flange compliance, fatigue load at 60 % of limit, fillet stress concentration 1.6, strength kept at 150 C (7075 0.80, magnesium 0.85).

## Re-based anchor: v44 (22 Dec)

v44_sill is the car as it stands (25 mm sill joining body and floor into one region for C3.12.2 b, lower engine cover sunk into the floor skin), standard mesh, 1250 iterations, averaged over iterations 650-1250. The run was interrupted by a container restart at iteration 330 and resumed from the saved state at 300.

| | v43_asbuilt | v44_sill |
|---|---|---|
| front wing | 0.448 | 0.452 |
| floor | 0.895 | 0.971 |
| rear wing | 0.409 | 0.503 |
| body | -0.383 | -0.528 |
| rear wheel | -0.230 | -0.282 |
| total ClA | 0.957 | 0.935 |
| CdA | 0.950 | 0.999 |
| front balance | 58 % | 53 % |
| gap to benchmark | 12.98 % | 13.13 % |

The difference in total (-0.022) is well inside the sample standard deviation (0.117), but drag is up 0.05. The history is not settled: total falls from 1.13 at iteration 650 to 0.79 at 1250, so the average depends on the window. v44 is adopted as anchor because it is the legal shape, not because it is better.

## Cooling air switched on (s13, quick mesh, 22 Dec)

`cfd.cooling.on: true`: 1.51 m3/s per side taken in through a 43 600 mm2 window on the sidepod front face at 34.6 m/s and blown out of 118 900 mm2 of the pod's rear deck at 29 m/s, 8 degrees above horizontal. Flow boundaries only; no internal duct or radiator. Forces on the two openings include the momentum the air carries across them. Reference s4_groove25 (closed pods).

| | closed pods | cooling on |
|---|---|---|
| floor | 1.073 | 0.866 |
| body + openings | -0.494 | -0.430 |
| rear wing | 0.436 | 0.453 |
| total ClA | 1.026 | 0.910 |
| total CdA | 1.076 | 1.070 |
| rear wing onset energy | 0.55 | 0.63 |

- Drag: inlet +0.093, exit -0.059, net cooling drag 0.034. The engine model's independent momentum estimate is 0.036 (tools/cooling_apertures.py), so the two agree. Total drag is unchanged because the pod front face no longer carries full stagnation pressure.
- Downforce: -0.116, more than twice quick-mesh scatter. The loss is on the floor (-0.21, partly offset by the body). Likely cause: with closed pods the air stagnating on the pod front face also presses on the floor's upper surface ahead of it; an open inlet relieves that pressure.
- Status: one coarse run. Not yet in the anchor; the closed-pod figures therefore flatter the car by roughly 0.1 ClA (about 0.35 s per lap). To be confirmed on the standard mesh, and the inlet position (higher, away from the floor) is the obvious thing to vary.

Inlet position (quick mesh): s14 (inlet 30 mm higher) total 0.891, floor 0.845; s15 (wide letterbox at the top of the pod face) total 0.879, floor 0.834; s13 was 0.910 / 0.866. All three inside scatter of each other: inlet position on the pod face does not recover the floor load, so the stagnation-relief explanation is not supported. Diagnostics s16-s18 (no flow / inlet only / exit only) separate the inlet, the exit and any meshing effect.

Diagnostics (quick mesh, 23 Dec): s18, exit flow only (inlet closed, so mass is added to the domain; diagnostic, not a physical car): total 1.146, floor 1.100, body -0.419, drag 0.996. Against sealed pods (1.026) the exit jet alone gains 0.12; against s13 (0.910) the inlet flow costs 0.24, wherever it sits on the pod face. The inlet takes air at 35 m/s, about 70 % of car speed, where the onset air behind the front wheel is slower, so it is over-drawing and lowering the pressure over the floor ahead of the pod. s19 enlarges the inlet to 76 400 mm2 (limit 80 000) for 19.8 m/s. s16 (no flow) and s17 (inlet only) crashed on a zero turbulence value at the exit; fixed, s16 re-queued.

s19 (inlet 76 400 mm2, 19.8 m/s): total 0.876, floor 0.803: no recovery, so over-drawing is not the cause either. s16 (openings present, no flow): total 1.037, floor 1.074, the same as sealed pods (1.026 / 1.073), so the openings' meshing is not the cause. Summary of the cooling series on the quick mesh:

| run | total ClA | floor | CdA |
|---|---|---|---|
| sealed pods (s4) | 1.026 | 1.073 | 1.076 |
| openings, no flow (s16) | 1.037 | 1.074 | 1.079 |
| exit flow only (s18) | 1.146 | 1.100 | 0.996 |
| full cooling, 43 600 mm2 inlet (s13) | 0.910 | 0.866 | 1.070 |
| inlet 30 mm higher (s14) | 0.891 | 0.845 | 1.083 |
| letterbox inlet (s15) | 0.879 | 0.834 | 1.078 |
| 76 400 mm2 inlet (s19) | 0.876 | 0.803 | 1.098 |

Conclusion: taking the cooling air into the pod costs 0.12-0.15 ClA in this model, independent of inlet position and size on the pod face; the exit jet over the rear deck gives some back. The mechanism is not identified. v45_cooling confirms on the standard mesh.

## Cooling confirmed on the standard mesh; anchor v45 (23 Dec)

v45_cooling: the v44 car with cooling air on (43 600 mm2 inlet, rear-deck exit), 1250 iterations, averaged 650-1250.

| | v44 sealed | v45 cooling |
|---|---|---|
| front wing | 0.452 | 0.455 |
| floor | 0.971 | 0.858 |
| rear wing | 0.503 | 0.568 |
| body + openings | -0.528 | -0.441 |
| wheels | -0.463 | -0.436 |
| total ClA | 0.935 | 1.004 |
| CdA | 0.999 | 1.013 |
| front balance | 53 % | 48 % |
| sample std | 0.117 | 0.074 |
| gap to benchmark | 13.13 % | 12.86 % |

The quick mesh said cooling costs 0.12-0.15; the standard mesh says it gains 0.07 (inside scatter of zero). The floor loss is there on both meshes (-0.11), but on the standard mesh the rear wing and body gain more. The history is also steadier (no drift). Cooling is switched on in car.yaml and v45 is the anchor: it is the more complete car and it is not slower. The quick mesh is therefore not a reliable judge of cooling changes in absolute terms; s20-s22 use it only to rank exit arrangements against s13.

## Cooling exit direction (quick mesh, 23 Dec)

Reference s13 (exit 8 degrees up, 29 m/s). A first attempt at these three ran with cooling off (the YAML key `on` parses as a boolean; renamed `enabled`) and was discarded.

| run | exit | exit speed | total ClA | rear wing | CdA |
|---|---|---|---|---|---|
| s13 | 8 deg up | 29 m/s | 0.910 | 0.453 | 1.070 |
| s22 | 15 deg up | 24 m/s | 0.887 | 0.413 | 1.074 |
| s21 | horizontal | 42 m/s | 1.025 | 0.563 | 1.066 |
| s20 | 8 deg up, rear half of deck only | 72 m/s | 0.979 | 0.536 | 1.035 |

The trend is monotonic in angle: the flatter the exit air leaves, the more the rear wing makes (+0.11 from 8 degrees to horizontal, twice quick-mesh scatter). s20's 72 m/s is above car speed and not achievable by a radiator duct; it is a sensitivity only. In this model exit speed follows from angle (same flow through the same deck area), so angle and speed are not separated. v46 confirms the horizontal exit on the standard mesh.

## Horizontal cooling exit confirmed on the standard mesh; anchor v46

Standard mesh, 1250 iterations, averaged over iterations 650-1250.

| | v45 (exit 8 deg up, 29 m/s) | v46 (exit horizontal, 42 m/s) |
|---|---|---|
| front wing | 0.455 | 0.456 |
| floor | 0.858 | 0.880 |
| rear wing | 0.568 | 0.625 |
| body | -0.417 | -0.410 |
| cooling exit | -0.024 | -0.037 |
| wheels (front / rear) | -0.180 / -0.256 | -0.179 / -0.254 |
| total ClA | 1.004 | 1.081 |
| CdA | 1.013 | 1.002 |
| sample std | 0.074 | 0.078 |
| gap to benchmark | 12.86 % | 12.66 % |

The gain is +0.077, about one sample standard deviation, and it has the same sign and the same owner (rear wing) as on the quick mesh (+0.11). Adopted: `cfd.cooling.exit_angle_deg: 0`, anchor v46.

Limits. The exit is a flow boundary on the upward-facing rear deck with the velocity vector imposed, so 42 m/s horizontal is what rear-facing louvres would have to deliver; there is no duct or radiator loss model behind it to say that speed is reachable. Angle and speed are still tied together (same flow, smaller projected area). s23-s25 on the quick mesh try to separate them.

## Exit speed against exit direction (quick mesh, s23-s25)

Reference s21 (horizontal, 42 m/s): 1.025, rear wing 0.563.

| run | exit | exit speed | total ClA | rear wing | floor | CdA |
|---|---|---|---|---|---|---|
| s24 | horizontal, band x 1700-3050 | 38 m/s | 1.031 | 0.561 | 0.888 | 1.074 |
| s21 | horizontal, band x 2150-3050 | 42 m/s | 1.025 | 0.563 | 0.884 | 1.066 |
| s25 | horizontal, band x 2450-3050 | 72 m/s | 1.018 | 0.564 | 0.917 | 1.036 |
| s23 | 6 deg down | 63 m/s | 1.075 | 0.623 | 0.924 | 1.051 |

At a fixed horizontal direction the rear wing does not care about exit speed (0.561-0.564 from 38 to 72 m/s). Direction is the lever, not speed. 6 degrees down is +0.05 (at quick-mesh scatter) but needs 63 m/s, above car speed, so it is not adopted. The exit study is closed at horizontal.

Onset flow at the rear wing (v46): 86 % of car speed, arriving 8 degrees downward (v45: 10 degrees). The main plane is set at 5 degrees, so it works at negative incidence. s26/s27 raise it to 9 degrees.

s26/s27 (main plane 9 degrees, flap unchanged) were rejected by the legality gate: the rear wing already fills RV-RW-PROFILES top to bottom, so a steeper main plane lifts the flap out of the roof. Legal trades found by search: main 7 / flap 22.5 and main 9 / flap 16.5 (flap was 27.5). Queued as s28_rw_7_22p5 and s28_rw_9_16p5.

## Rear wing: main-plane angle traded against flap angle (quick mesh, s28)

| run | main / flap | total ClA | rear wing ClA | rear wing CdA | CdA |
|---|---|---|---|---|---|
| s21 (car) | 5 / 27.5 | 1.025 | 0.563 | 0.096 | 1.066 |
| s28_rw_7_22p5 | 7 / 22.5 | 0.909 | 0.452 | 0.079 | 1.035 |
| s28_rw_9_16p5 | 9 / 16.5 | 0.814 | 0.333 | 0.067 | 1.008 |

A clear, monotonic loss (five times scatter at 9 degrees): inside this box the flap angle is worth far more than the main-plane angle, even though the onset flow is 8-10 degrees downward. Not adopted; the current split stays. Follow-up s29: flap camber 0.12 -> 0.14 and 0.16 at the same angles (both legal; more main-plane camber and a longer flap chord are not).

## Rear wing flap camber (quick mesh, s29)

| run | flap camber | total ClA | rear wing |
|---|---|---|---|
| s21 (car) | 0.12 | 1.025 | 0.563 |
| s29_rw_flapcamber14 | 0.14 | 0.999 | 0.536 |
| s29_rw_flapcamber16 | 0.16 | 0.994 | 0.526 |

No gain (slightly down, inside scatter). With s28 this closes the rear wing section study: angle split and camber are at or near their best inside RV-RW-PROFILES; the wing is limited by the box and by the air it is given (86 % of car speed), not by its sections.

Where the body lift sits (v46 strips): sidepod tops about -0.55 and the rear of the engine deck about -0.25, partly offset by +0.35 on the pod undersides. The pod top is a hump (455 -> 555 mm at x = 2050, then falling). s30 screens a top that peaks at x = 1700 and falls steadily to the rear (a downwash ramp).

## Sidepod top as a downwash ramp (quick mesh, s30)

| run | pod top | total ClA | floor | rear wing | body | CdA |
|---|---|---|---|---|---|---|
| s21 (car) | hump, peak 555 at x = 2050 | 1.025 | 0.884 | 0.563 | -0.422 | 1.066 |
| s30_pod_ramp | peak 545 at x = 1700, falling | 1.085 | 1.015 | 0.514 | -0.444 | 1.063 |
| s30_pod_ramp_low | same, 45 mm lower | 1.074 | 0.991 | 0.519 | -0.438 | 1.071 |

Both variants +0.05 to +0.06 (at quick-mesh scatter, but two runs agree). Not the expected mechanism: body lift did not fall; the floor gained 0.11-0.13 and the rear wing lost 0.05. Exit speed rose to 51-57 m/s because the deck band shrank. v47 confirms the first variant on the standard mesh with the exit band lengthened to keep exit air under car speed.

## Sidepod ramp on the standard mesh (v47): not adopted

Standard mesh, 1250 iterations, averaged over 650-1250.

| | v46 (car) | v47 (pod ramp, exit band x 1900-3050) |
|---|---|---|
| floor | 0.880 | 0.914 |
| rear wing | 0.625 | 0.532 |
| body | -0.410 | -0.403 |
| total ClA | 1.081 | 1.031 |
| CdA | 1.002 | 1.009 |
| sample std | 0.078 | 0.099 |

The floor gain is real but small (+0.03, against +0.13 on the quick mesh) and the rear wing loses 0.09 (quick mesh: 0.05). Net -0.05; pod stations stay as they are. This is the second time the quick mesh has mis-ranked a change whose effect runs through the rear wing (cooling in v45 the other way): it under-resolves the air arriving at the rear wing. From here, changes upstream of the rear wing are judged on the standard mesh only; the quick mesh is kept for floor-only and wing-section questions.

## Ride-height map from CFD (quick mesh, 24 Dec)

Reference s21 (front 20 / rear 45 mm): 1.025.

| run | front / rear mm | total ClA | floor | front wing | rear wing | CdA |
|---|---|---|---|---|---|---|
| h_30_45 | 30 / 45 | 0.868 | 0.780 | 0.423 | 0.559 | 1.031 |
| s21 | 20 / 45 | 1.025 | 0.884 | 0.470 | 0.563 | 1.066 |
| h_12_45 | 12 / 45 | 1.125 | 0.972 | 0.504 | 0.570 | 1.060 |
| h_20_35 | 20 / 35 | 0.892 | 0.861 | 0.449 | 0.490 | 1.035 |
| h_20_60 | 20 / 60 | 1.005 | 0.850 | 0.496 | 0.553 | 1.069 |

Front height: about +0.013 ClA per mm lower, monotonic over 30 -> 12 mm. Rear: 45 mm is the best of three. Not adopted: needs the standard mesh and a grounding check (plank and front wing under braking dive) first. h_8_45 and h_12_55 queued.

| run | front / rear mm | total ClA | floor | front wing | rear wing | CdA |
|---|---|---|---|---|---|---|
| h_8_45 | 8 / 45 | 1.026 | 0.788 | 0.525 | 0.607 | 1.055 |
| h_12_55 | 12 / 55 | 1.028 | 0.789 | 0.522 | 0.609 | 1.054 |

Past 12 / 45 the floor drops from 0.97 to 0.79 in both directions (lower front, or higher rear), while the wings keep gaining: the floor stalls once the nose-down attitude passes roughly 35 mm over the wheelbase. So 12 / 45 is a narrow peak on this mesh, with a cliff 4 mm away. v48 checks it on the standard mesh.

v48_rh12 (standard mesh, 12 / 45) diverged at iteration 281: floating point exception in the pressure solver, 55 highly skewed cells in the mesh. No result. Replaced by v48_rh15 (15 / 45), which is also the more usable setting, away from the cliff.

## Ride height adopted: 15 / 45 mm, anchor v48 (25 Dec)

Standard mesh, 1250 iterations, averaged over 650-1250. Same mesh settings and cell count as v46 (3.10 M against 3.11 M).

| | v46 (20 / 45) | v48 (15 / 45) |
|---|---|---|
| front wing | 0.456 | 0.489 |
| floor | 0.880 | 1.011 |
| rear wing | 0.625 | 0.565 |
| body | -0.410 | -0.334 |
| wheels (front / rear) | -0.179 / -0.254 | -0.169 / -0.270 |
| total ClA | 1.081 | 1.256 |
| CdA | 1.002 | 1.010 |
| front balance | 44 % | 54 % |
| sample std | 0.078 | 0.060 |
| gap to benchmark | 12.66 % | 12.08 % |

+0.175, more than twice the sample standard deviation, steady history (1.21-1.32 over the last 250 iterations). The first reading at 650 iterations was 1.43 and did not hold. The quick mesh predicted +0.065 for this step: it under-read the floor again.

What it costs:

- Balance. 54 % of the downforce is now on the front axle against a 44-45 % target. The lap model already charges for this (12.08 % is with the imbalance). v49 takes the front flaps back to 2 / 3 degrees to rebalance.
- Grounding (`f1car.rigs.platform`, static heights set so the car sits at 15 / 45 at 180 km/h: 18.5 / 48 mm). Plank clearance 13.8 mm at 100 km/h, 11.4 at 180, 8.5 at 250, 4.4 at 330. Positive everywhere in steady running; braking dive and kerbs not yet checked. The rig's clearance formula used min(front, rear) - 10, which ignored that the plank's lowest point is its front end 730 mm behind the axle; corrected.
- The floor-stall cliff seen on the quick mesh at 8 / 45 is at the 330 km/h attitude (7.8 / 38.6). On a straight that sheds downforce and drag, which is not a loss, but it is unverified on the standard mesh (the 12 mm run diverged).

Basis issue found, not fixed: car.yaml's static ride heights (40 / 60) never matched the attitude the CFD runs at. Setting them to the consistent 18.5 / 48 moves the benchmark car's calibration as well (its ClA 5.35 -> 5.62) and shifts every gap figure up by about 0.9 points (v46 13.58 %, v48 13.06 %). The improvement from v46 to v48 is 0.5-0.6 points on either basis. The static heights are left at 40 / 60 so the gap series stays comparable; re-basing is a separate, explicit step.

## Braking dive at the 15 / 45 mm ride height (26 Dec)

New check `rigs.braking_dive`: aero-settled ride height plus the load moved to the front axle at peak braking,
taken on springs and tyres, quasi-static. Static setting 18.5 / 48 mm (the setting that gives 15 / 45 at 180 km/h).

| From | Peak decel | Front ride height | Plank clearance, no anti-dive | With 50 % anti-dive |
|---|---|---|---|---|
| 330 km/h | 4.2 g | −2.1 mm | **−1.1 mm (contact)** | +0.7 mm |
| 300 km/h | 3.9 g | 0.4 mm | 0.9 mm | n/a |
| 250 km/h | 3.3 g | 4.2 mm | 4.1 mm | 5.6 mm |
| 200 km/h | 2.8 g | 7.5 mm | 6.9 mm | n/a |
| 100 km/h | 2.2 g | 12.2 mm | 10.9 mm | n/a |

Reading: the adopted ride height is not safe under braking above about 300 km/h without help. Anti-dive front
geometry alone (50 %) leaves under 1 mm, which a damper overshoot or any bump removes. Raising the static front to
24 mm gives 2.6 mm at 330 km/h but gives away the front height that produced the gain. What real cars do, and what
this car does not yet have: a front heave (third) spring with a bump stop that stiffens sharply at high load, plus
anti-dive, and they accept light skid-block contact. **Open:** design the heave element and anti-dive geometry;
until then the 15 / 45 result holds for mid-speed corners and is unproven for the heaviest braking zones.
Not modelled: damper transients, kerbs, tyre squash growth with speed.

## Front-wing trim at 15 / 45 mm (v49): not adopted (26 Dec)

Aim: move the front share of downforce from 54 % back toward 44-45 % by cutting the two rear front-wing flaps
from 4.0 / 5.5 deg to 2.0 / 3.0 deg. Standard mesh, settled average over iterations 650-1250.

| | v48 | v49 (trimmed) |
|---|---|---|
| Front wing | 0.489 | 0.414 |
| Floor | 1.011 | 0.931 |
| Rear wing | 0.565 | 0.545 |
| Body | −0.334 | −0.362 |
| Total ClA | 1.256 | 1.042 |
| CdA | 1.010 | 1.004 |
| Front share | 53.8 % | 51.1 % |
| Sample std | 0.060 | 0.095 |
| Benchmark gap | 12.08 % | 12.66 % |

Reading: the trim took 0.075 off the front wing as intended, but the floor lost 0.08 with it and the rear wing did
not gain. The front share moved only 2.7 points for a 0.21 loss in total. The first reading at 650 iterations
(1.304, rear wing 0.685) was wrong again; third time a first reading has overstated. Conclusion: on this car the
front wing loading feeds the floor, so balance has to come from adding rear load, not from removing front load.
Anchor stays v48.

## High-speed attitude on the standard mesh (v50, 11 / 42 mm): floor holds (26 Dec)

Question: the quick mesh showed the floor stalling near 8 mm front. Does the car lose its floor as it sinks with
speed? 11 / 42 mm is roughly the attitude at 250 km/h. Standard mesh, settled average over iterations 650-1250.

| | v48 (15 / 45) | v50 (11 / 42) |
|---|---|---|
| Front wing | 0.489 | 0.501 |
| Floor | 1.011 | 0.959 |
| Rear wing | 0.565 | 0.632 |
| Total ClA | 1.256 | 1.259 |
| CdA | 1.010 | 0.983 |
| Front share | 53.8 % | 50.4 % |
| Sample std | 0.060 | 0.066 |
| Gap if used as the anchor | 12.08 % | 11.65 % |

Reading: no stall at 11 mm; total is unchanged within noise, the floor gives up 0.05 and the rear wing gains 0.07,
so the balance moves rearward and drag falls. Caveat: the last 200 iterations sit lower (1.16-1.22) than the mean,
so the run may still be drifting down. Not adopted as the anchor: 11 mm at 180 km/h would put the plank on the
ground under braking even earlier than 15 mm does (see the braking-dive section). What it suggests: the rear wing
gain came with the lower rear, so the next run isolates rear height at 15 mm front (v51, 15 / 42).
Operational note: this run was repeated from iteration 650 after the disk filled; solver files of closed meshing
trials (fms_*) were removed to make room.

## Rear ride height at 15 mm front (v51, 15 / 41 mm): not adopted (26 Dec)

Aim: v50 (11 / 42) loaded the rear wing more; test whether a lower rear alone does that. 15 / 42 diverged twice
about 20 iterations after the switch to second order (stable at first order, so a bad cell in that mesh), so the
test was run at 15 / 41. Standard mesh, settled average over iterations 650-1250.

| | v48 (15 / 45) | v51 (15 / 41) | v50 (11 / 42) |
|---|---|---|---|
| Front wing | 0.489 | 0.474 | 0.501 |
| Floor | 1.011 | 0.943 | 0.959 |
| Rear wing | 0.565 | 0.579 | 0.632 |
| Body | −0.334 | −0.373 | −0.366 |
| Total ClA | 1.256 | 1.136 | 1.259 |
| CdA | 1.010 | 1.002 | 0.983 |
| Front share | 53.8 % | 51.7 % | 50.4 % |
| Sample std | 0.060 | 0.073 | 0.066 |
| Gap | 12.08 % | 12.35 % | 11.65 % |

Reading: lowering the rear alone costs the floor 0.07 (less rake, less expansion) and barely helps the rear wing.
The v50 result therefore came from the lower front, not the lower rear: the floor wants rake of about 30 mm and
the lowest front height the plank allows. Rear height stays 45 mm. The three runs also show the size of what can
be resolved: differences under about 0.08 in total ClA are not distinguishable on this mesh.

## Diffuser roof: earlier and steeper is worse (s31-s33, quick mesh, 26 Dec)

Aim: load the rear of the floor more to move balance rearward. The standard-mesh run of the full shape (v52)
diverged from the first 100 iterations with a normal-looking mesh (cause not found; its records were removed).
Quick mesh, 15 / 45 mm:

| Roof | Floor | Rear wing | Total ClA | Front share |
|---|---|---|---|---|
| s31 baseline parabola | 0.907 | 0.610 | 1.108 | 49 % |
| s32 halfway to steep | 0.874 | 0.597 | 1.075 | 51 % |
| s33 early / steep (70 mm at XR−600, 130 at XR−300) | 0.841 | 0.567 | 1.012 | 53 % |

Reading: a steady loss, three times the quick-mesh scatter end to end, and the balance moves the wrong way: the
steeper roof separates sooner and feeds a worse wake to the rear wing. The other direction (later, gentler) is
queued as s34 / s35. Note the quick mesh reads the 15 / 45 reference at 49 % front against 54 % on the standard
mesh, so balance from the quick mesh is indicative only.

Later / gentler roof (same day): s34 (half step gentler) 1.093, floor 0.881, rear wing 0.616; s35 (full step
gentler) 1.100, floor 0.903, rear wing 0.603; baseline 1.108. All within scatter (0.03-0.05). The baseline
parabola sits on a plateau: gentler changes nothing, steeper loses. Diffuser roof study closed.

## Front heave bump stop and anti-dive adopted (26 Dec)

Closes the open item from the braking-dive section. Two changes in `car/car.yaml`:

1. **Anti-dive geometry.** Front lower wishbone rear inner mount raised 8 mm (z 205 -> 213), upper rear inner mount
   lowered 7 mm (z 385 -> 378). The wishbone axes now converge behind the axle above the ground;
   `suspension.anti_dive_slope` gives 46 % anti-dive at the ideal brake balance (it was −5 %, slightly pro-dive).
   Tie-rod inner height re-tuned 242 -> 244.7 mm for zero bump steer. Roll centre rises 47 -> 68 mm.
   C10.3.1, C10.2.6b, C10.3.4 still pass; bodywork legality gate passes.
2. **Bump stop on the front heave element.** Engages after 3.5 mm of wheel travel below static (just past the
   180 km/h attitude, so the mid-speed platform is unchanged) and adds 600 N/mm per wheel.

Plank clearance at peak braking, static 18.5 / 48 mm (`rigs.braking_dive`):

| From | Before | Now |
|---|---|---|
| 330 km/h (4.2 g) | −1.1 mm | 2.7 mm |
| 300 km/h | 0.9 mm | 4.1 mm |
| 250 km/h | 4.1 mm | 6.3 mm |

Steady running: 15.0 / 44.9 mm at 180 km/h (unchanged), 8.8 / 38.5 at 330 km/h (was 7.8). Doubling the stop rate
to 1200 N/mm gains only 0.4 mm: what is left is tyre squash, which no spring removes.
Not done: the stop itself is not designed as a part (stack, housing, fasteners), the moved mounts are not checked
against the chassis structure, damper transients and kerbs are not modelled, and anti-dive changes brake feel and
front grip over bumps, which nothing here measures. Benchmark gap unchanged at 12.08 % (the lap model does not use
these). v53 re-runs 15 / 45 on the standard mesh with the moved links.

## Anchor v53: the car with the anti-dive links (26 Dec)

Standard mesh, 15 / 45 mm, settled average over iterations 650-1250. Same body as v48; only the two moved
front wishbone mounts and the tie rod differ.

| | v48 | v53 |
|---|---|---|
| Front wing | 0.489 | 0.489 |
| Floor | 1.011 | 1.025 |
| Rear wing | 0.565 | 0.574 |
| Body | −0.334 | −0.333 |
| Total ClA | 1.256 | 1.289 |
| CdA | 1.010 | 0.994 |
| Front share | 53.8 % | 52.8 % |
| Sample std | 0.060 | 0.063 |
| Gap | 12.08 % | 11.79 % |

Reading: the moved links cost nothing. The +0.033 is inside the run-to-run resolution (about 0.08), so this is a
repeat of v48, not a gain; every component agrees within 0.015. v53 becomes the anchor because it is the geometry
the car file now describes. The 0.3-point change in gap is noise-level and should be read that way.

## 13 / 43 mm (v54): not adopted; the floor is at the edge of stall below 15 mm (27 Dec)

Standard mesh, anti-dive links, settled average over iterations 650-1250.

| | v53 (15 / 45) | v54 (13 / 43) | v50 (11 / 42, old links) |
|---|---|---|---|
| Floor | 1.025 | 0.888 | 0.959 |
| Rear wing | 0.574 | 0.577 | 0.632 |
| Body | −0.333 | −0.422 | −0.366 |
| Total ClA | 1.289 | 1.064 | 1.259 |
| Sample std | 0.063 | 0.108 | 0.066 |
| Gap | 11.79 % | 12.56 % | 11.65 % |

Reading: 2 mm lower loses 0.22, and the run is unsteady: the history falls from 1.2 to 0.9-1.0 over the window and
never settles (std 0.108, the highest of any anchor-quality run). v50 at 11 / 42 also drifted down in its last 200
iterations. Together with the quick-mesh map (peak at 12 mm, collapse at 8 mm) this says the floor is close to
stall anywhere below 15 mm and which side it lands on is not repeatable on this mesh. 15 / 45 stays: it has now
given 1.256 and 1.289 on two meshes with a steady history. A lower front is not a usable gain with this floor.
What a team would do next is make the floor tolerant of low ride height (edge sealing, mouth feed) rather than
chase the height; that is the same floor-mouth energy problem (0.68 inner / 0.38 outer) already recorded.

## Front heave bump stop as a part (27 Dec; `f1car/joints/heave_stop.py`)

The stop adopted on 26 Dec is now a sized part: ten disc springs, DIN 2093 series A size 31.5 x 16.3 x 1.75,
stacked 2 in parallel x 5 in series on a 16 mm guide pin; a shoulder on the pin stops each disc at 85 % of flat;
the cap the stack bears on is held by 4 x M5 class 12.9 into the 7075 heave element body.

| Check | Value | Limit |
|---|---|---|
| Stack rate at the element | 3180 N/mm (572 N/mm per wheel) | car file asks 3333 (600); within 15 % |
| Working force, peak braking from 330 km/h | 2.8 kN, 25 % of travel | < 75 % |
| Bump case, 3 x working | 8.4 kN, 82 % of travel | before the 85 % solid stop |
| Disc edge stress at the solid stop | 2280 MPa | 2600 MPa |
| Stack length / diameter | 0.67 | < 3 |
| Cap separation reserve at the bump load | 5.2 | >= 1.25 |
| Bolt reserve to proof | 1.38 | >= 1.25 |
| Thread strip reserve in the body | 1.61 | >= 1.25 |

All eight pass; one test added (24 tests). Honest limits: the disc dimensions and the 2600 MPa allowable are
catalogue-level values from memory, not read from the standard; the heave element motion ratio (0.6) is assumed
because the inboard front suspension is not yet laid out; the bump factor of 3 is a judgement, and at 82 % against
an 85 % stop the margin on it is thin; disc fatigue under repeated braking is not checked; the part is not in CAD.

## Floor mouth and throat re-checked at 15 mm front (s36-s39, quick mesh)

The earlier optimum for the tunnel mouth (lead height 100 mm) and throat (0 mm) was found at a 20 mm front
ride height. Re-checked at 15 / 45 mm with the anti-dive links, quick mesh (scatter 0.03-0.05):

| Run | Change | Total ClA | Floor | Rear wing | Body | Front share |
|---|---|---|---|---|---|---|
| s36_ref_antidive | reference (lead 100, throat 0) | 0.949 | 0.797 | 0.578 | -0.443 | 52 % |
| s37_lead130 | mouth lead height 130 mm | 0.933 | 0.775 | 0.569 | -0.418 | 52 % |
| s38_lead70 | mouth lead height 70 mm | 0.984 | 0.863 | 0.603 | -0.495 | 49 % |
| s39_throat5 | throat raised 5 mm | 0.920 | 0.794 | 0.558 | -0.436 | 53 % |

- Lead height is monotonic over 130 / 100 / 70 mm (0.933 / 0.949 / 0.984); the floor alone gains 0.066 at
  70 mm, part of it handed back by the body above. The total gain (0.035) is at the edge of the quick-mesh
  scatter, so it is a candidate, not a result: standard-mesh run v55_lead70 decides.
- Raising the throat loses; throat stays at 0.
- Caution on the reference: s36 reads 0.949 where s31 (same settings, old wishbone mounts) read 1.108. The
  standard mesh saw no such loss from the links (v48 1.256, v53 1.289). The quick mesh is therefore not
  trustworthy for the absolute level across a suspension change; only the within-study ranking is used.

## Lower floor mouth on the standard mesh (v55, lead 70 mm): not confirmed, not adopted

Settled average over iterations 650-1250: total ClA 1.258 (std 0.056), floor 1.003, rear wing 0.559,
front share 53.5 %, gap 12.0 %. Anchor v53: 1.289, floor 1.025, rear wing 0.574. The difference (-0.03) is
inside the standard-mesh resolution (0.08), so the quick-mesh gain (+0.035, s38) is not real. Mouth lead
height stays at 100 mm. Mouth energy is unchanged (inner 0.70, outer 0.37): the mouth height does not
address the wheel-wake air at the outer mouth. This closes the mouth/throat settings at 15 mm front.

## Straight Mode run in CFD for the first time (v56): drag lower than assumed; anchor added

Until now Straight Mode (both wings opened) was never run in CFD: the vehicle model scaled the low-order
model's corner-to-straight ratio by the corner-mode CFD result. v56 runs the car with the wings at their
`straight` settings (15 / 45 mm, standard mesh, settled average over iterations 650-1250, std 0.068).

| | Corner (v53) | Straight (v56) | Straight as assumed before |
|---|---|---|---|
| Total ClA | 1.289 | 0.970 | 1.074 |
| CdA (pressure) | 0.994 | 0.862 | - |
| CdA incl. skin friction | 1.088 | 0.955 | 1.003 |
| Front share | 52.8 % | 76.5 % | 58.8 % |
| Front wing ClA / CdA | 0.489 / 0.037 | 0.479 / 0.040 | |
| Rear wing ClA / CdA | 0.574 / 0.087 | 0.241 / 0.032 | |
| Rear wheels CdA | 0.267 | 0.201 | |
| Floor ClA | 1.025 | 1.009 | |

- Drag falls 12 % with the wings open, not the 8 % assumed. Of the 0.133 saved, 0.055 is the rear wing itself
  and 0.066 the rear wheels behind it; the floor keeps its load (the assumed 10 % floor loss does not occur).
- `aero_anchor_straight: v56_straight_mode` now feeds the vehicle model directly. Gap 11.79 -> 11.64 %.
  This is a measurement replacing an assumption, not a design gain.
- Finding: the front wing does not unload in Straight Mode (0.479 against 0.489), so the balance goes to
  76.5 % front. The `straight` front settings raise the main plane 1 -> 2 deg while lowering the flaps, which
  cancels. A car this front-heavy at top speed would be unstable in fast kinks and under braking onset; the
  lap model does not penalise it. v57 opens the front flaps further.
- Remaining straight-line drag: wheels 0.40, body 0.32, cooling inlet 0.10, wings 0.07 together.

## Straight Mode with the front flaps opened further (v57): not adopted

Front `straight` settings main 0 deg, flaps -3 / -4 deg (v56: 2 / 1 / 2 deg); rear as v56. Standard mesh,
settled average over iterations 650-1250, std 0.089.

| | v56 | v57 |
|---|---|---|
| Front wing ClA / CdA | 0.479 / 0.040 | 0.255 / 0.025 |
| Floor ClA | 1.009 | 0.921 |
| Rear wheels CdA | 0.201 | 0.227 |
| Total ClA | 0.970 | 0.587 |
| CdA incl. skin friction | 0.955 | 0.988 |
| Front share | 76.5 % | 64.7 % |
| Gap if used as the straight anchor | 11.64 % | 11.74 % |

The front wing halves its load and saves 0.015 of its own drag, but total drag does not fall (the rear wheels
and floor take it back; the 0.03 difference is near the resolution) and 0.38 of downforce is lost. The balance
improves to 65 % front but is still far forward, because the rear of the car carries almost nothing with the
rear wing open. v56 stays as the straight anchor. The front-heavy Straight Mode balance remains an open item:
it cannot be fixed from the front wing alone, and the lap model does not yet penalise it.

## Mechanical setup sweep in the lap model (`tools/setup_sweep.py`): no real gain; car is rear-limited

Front roll-stiffness share 0.40-0.74 and front weight fraction 0.44 / 0.45 / 0.46 (the legal band), our car only,
benchmark car held at the setup it was calibrated with. Median gap over the ten circuits:

| Front weight | share 0.40 | 0.48 | 0.56 (car) | 0.62 | 0.68+ |
|---|---|---|---|---|---|
| 0.44 | 12.20 | 11.86 | 11.59 | 11.57 | 11.57 |
| 0.45 (car) | 12.25 | 11.89 | 11.64 | 11.59 | 11.59 |
| 0.46 | 12.31 | 11.93 | 11.70 | 11.66 | 11.66 |

- Best case 11.57 against 11.64: 0.07 points, below what the model can be trusted to. Not adopted. (Putting 0.62
  into car.yaml also moves the benchmark car, which shares the default and gains more from it, and it fails the
  anti-roll bar sizing check; both reverted.)
- What the sweep does show: our car is rear-axle limited at every speed above 100 km/h, because 53 % of the
  downforce is on the front axle against 45 % of the weight. Load added at the rear is worth more lap time than
  load added at the front; front load beyond the rear's capacity is not used. Aero work should be judged on rear
  axle load, not only on the total.

## Rear Lip winglets (C3.14.3) tried on the standard mesh (v58): no gain, not adopted

The rules require a "Rear Lip" on each rear upright and the car had none. A two-element
winglet (200 mm + 100 mm chord, 106 mm span, between the tyre inner face and the diffuser
wall, 58 mm above the ground) was added as an optional part (`wheels.rear_lip`) with its
own force region. The legal volume RV-RWH-LIP is an FIA CAD file that is not public, so
the part's legality cannot be checked.

Settled reading (iterations 650-1250), 15/45 mm ride height:

| | v53 (current car) | v58 (with lip) |
|---|---|---|
| Total ClA | 1.289 | 1.147 (std 0.038) |
| Floor | 1.025 | 0.955 |
| Rear wing | 0.574 | 0.511 |
| Rear lip itself | - | 0.008 |
| Front share | 52.8 % | 59 % |
| Lap gap | 11.79 % | 12.49 % |

The winglet carries almost nothing: 0.008 against roughly 0.06 expected from its area in
clean air. It sits in slow air beside the rear tyre contact patch, and it costs the floor
and rear wing more than it adds. Not adopted; the part stays in the code, switched off.
What this says about the car: the air between the rear tyre and the diffuser wall is low
energy, which is the same region the floor edge loss maps flag.

## What front and rear aero load are each worth in the lap model (balance sweep)

`python tools/balance_sweep.py` varies our car's corner-mode front and rear axle loads separately
(current: front 0.681, rear 0.608, gap 11.64 %).

| Change | Gap |
|---|---|
| rear +0.05 / +0.10 / +0.20 | 11.32 / 11.05 / 10.80 % |
| front +0.10 | 11.58 % |
| front -0.10 / -0.20 | 11.80 / 12.44 % |
| same total moved to 45 % front | 11.62 % |

Reading: at today's level the rear axle limits, so the first 0.10 of rear load is worth ten times
the same on the front. Past about +0.15 at the rear the front becomes the limit and the gain fades.
Moving load from front to rear at the same total is worth nothing. So balance is not the car's
problem; the level is, and it has to be added rear first, then front to match (the front wing has
0.9 in hand, see the wing-alone table).

## Tyre ramp ahead of the rear tyre (v59, standard mesh): no resolvable change, not adopted

`floor.tyre_ramp: [-600, -350, 170, 360, 780]` (built earlier from the PERRINN study, never run).
Settled (650-1250): total 1.305 (std 0.066) against 1.289; floor 1.033 against 1.025; rear wing
0.581 against 0.574; front share 52 %; gap 11.54 % against 11.79 % on the same basis. First pass
read 1.457, another case of the first pass overstating. The difference is a fifth of what this
mesh can resolve, so it is not adopted. The legal volume leaves only a small ramp (wetted area
+0.02 m2), which is why it does little.

## More rake on the standard mesh (v60, 15 / 52 mm): promising, trend being confirmed with v61

Settled (650-1250): total 1.353 (std 0.058) against 1.289; floor 1.046 against 1.025; rear wing
0.617 against 0.574; front share 50 % against 53 %; rear-axle load 0.68 against 0.61; gap 11.30 %
against 11.79 % on the same basis. The total is just inside the 0.08 this mesh resolves, but the
rear-axle load moved by the same amount and it is the rear the lap model pays for. Not adopted on
one point: v61 runs 15 / 60 mm to see whether the trend continues. Adopting a taller rear also
needs the ride-height and plank checks re-run at the new static setting.

## Rake trend (v61, 15 / 60 mm): gain does not continue; rake not adopted

Settled: total 1.150 (std 0.087), floor 0.890, rear wing 0.621, front share 53 %, gap 12.28 %.
Rear ride height on the standard mesh at 15 mm front now reads:

| Rear, mm | 41 | 45 | 45 (v48) | 52 | 60 |
|---|---|---|---|---|---|
| Total ClA | 1.136 | 1.289 | 1.256 | 1.353 | 1.150 |

A broad best between 45 and 52 mm, falling away on both sides. The 52 mm point is 0.064 above
45 mm, inside the 0.08 resolution, so the reference stays at 45 mm. The floor loses 0.16 at 60 mm:
the diffuser stops holding at that height. Open weakness: neighbouring points differ by up to 0.2,
so case-to-case repeatability is being measured directly with v62 (15 / 46 mm, a 1 mm change that
should read the same as v53).

## Repeatability of the standard mesh (v62, 15 / 46 mm): 0.14, not 0.08

A 1 mm change in rear ride height, which should read the same as the reference:

| | v53 (15 / 45) | v62 (15 / 46) |
|---|---|---|
| Total ClA | 1.289 | 1.152 (std 0.073) |
| Floor | 1.025 | 0.938 |
| Rear wing | 0.574 | 0.536 |
| Front share | 53 % | 55 % |
| Gap | 11.79 % | 12.14 % |

So case-to-case repeatability is about 0.14 in total ClA (0.35 points of gap), nearly twice the
0.08 used until now. The six settled runs at or within 1 mm of the reference attitude with small or
no geometry change (v48 1.256, v53 1.289, v55 1.258, v58 1.147, v59 1.305, v62 1.152) average 1.23
with a spread (standard deviation) of 0.07. Consequences:

- The reference car is best stated as 1.23 +/- 0.07, not 1.289. v53 sits on the high side, so the
  quoted 11.64 % gap is about 0.2 points flattering; about 11.8 % is the fair figure.
- None of v55, v58, v59, v60 is distinguishable from the reference on a single run. The rear lip
  (v58) is not shown to hurt, only shown not to carry load itself (0.008).
- The scatter sits in the floor (0.94-1.05) and rear wing (0.51-0.62) together, which points at the
  diffuser flow switching between two states rather than at random mesh error.
- From here a design change is judged on two runs 1 mm apart, not one.

## Rake adopted: 15 / 52 mm (v60 + v63), anchor moved to v60

Two runs 1 mm apart, as the repeatability rule requires:

| Pair | Total ClA | Front share | Gap (old basis) |
|---|---|---|---|
| 15 / 45 and 15 / 46 (v53, v62) | 1.289, 1.152 | 53 %, 55 % | 11.79, 12.14 % |
| 15 / 52 and 15 / 51 (v60, v63) | 1.353, 1.355 | 50 %, 50 % | 11.30, 11.25 % |

Both rake runs sit above the reference band (1.23 +/- 0.07) and agree with each other to 0.002.
The gain is at the rear axle (rear wing 0.62-0.64 against 0.54-0.57). `aero_anchor` is now
v60_rh15_52 and new runs default to 15 / 52 mm. Benchmark: 11.30 % (was quoted 11.64 %, fair
figure about 11.8 %). Open: the Straight Mode anchor (v56) was run at 15 / 45; the static ride
heights, plank clearance at top speed and the heave-stop engagement have not been re-derived for
the taller rear; 60 mm is clearly too high (v61 1.150), so the margin above 52 mm is not known.

## Front flaps 6 / 8 deg at 15 / 52 mm (v64): more downforce, no lap time; not adopted yet

Settled: total 1.470 (std 0.041) against the reference pair 1.353 / 1.355; front wing 0.587
against 0.496; floor 1.063 (not hurt); rear wing 0.617; front share 55 %; gap 11.26 % against
11.30 / 11.25 %. The extra 0.09 is all on the front axle, which the rear cannot match, so the lap
model returns nothing for it. Useful finding all the same: at this rake the front wing can be
loaded without costing the floor, so front load is available the moment rear load is found.
Follow-up v65: the same flaps at 15 / 56 mm, since rake moves load rearward.

## Front flaps 6 / 8 deg with more rake (v65, v66): no lap gain, not adopted

v65 (15 / 56 mm) diverged at iteration 451 and gave no reading. v66 (15 / 55 mm) settled at total
1.427 (std 0.043), front wing 0.592, floor 1.036, rear wing 0.639, front share 55 %, gap 11.37 %.
So with v64 (1.470, 55 %, 11.26 %) the flaps are worth about +0.09 total on two runs, all at the
front, and 3 mm more rake does not move the balance back. Lap gap is unchanged from the reference
(11.30 / 11.25 %). A setup check in the lap model with the v64 aero (front weight 0.45 / 0.46, roll
share 0.48-0.64) found at best 11.17 %, at a roll share the anti-roll bar sizing does not support.
Not adopted. The car needs rear load before the front wing's reserve is worth anything.

Method note: single-run verdicts before v62 (for example the sidepod ramp v47 and the lower floor
mouth v55) were made against a resolution of 0.08 that is really 0.14, so they are weaker than
recorded. `tools/extend_run.sh NAME 2450` now runs a case on to a longer average, to measure how
far the 600-iteration mean wanders.

## Bodywork hanging into the diffuser tunnel (found after v67 / v68 diverged)

- v67 (15 / 53 mm) and v68 (same, mesh skewness limit 6) both blew up. v68 still had 29 highly skew faces, so the
  skewness limit was not the cause. The blow-up was traced cell by cell to x = 3.08 m, y = 0.19 m, z = 0.14 m: a slot
  one cell (5 mm) thick between a `body` face and a `floor` face.
- Cause: behind the diffuser kick the floor rises (underside 75 mm at XR - 450, 130 mm at XR - 150) but the groove-fill
  sill, the lower engine cover edge and the sidepod tails were drawn with flat bottoms at Z = 69-72. From x = 2960 to
  3250 they hung 18-25 mm below the tunnel roof, inside the diffuser, with a 3-35 mm slot above them.
- This has been in every run since the sill was added, and the sidepod tail part since before that. It is a plausible
  source of the 0.14 run-to-run scatter (flow in the slot can switch) as well as of the divergences.
- Fix: all bodywork is trimmed to 4 mm above the tunnel roof's underside (`body.clip_to_floor`, on by default).
  Tests 24 pass. v69 re-runs the 15 / 52 mm reference with the fix; a second run 1 mm apart follows.

### Result: trimmed bodywork adopted (v69 + v70)

| Run | Rear ride | Geometry | Total ClA | Floor | Rear wing | Gap |
|---|---|---|---|---|---|---|
| v60 | 52 | old | 1.353 | 1.046 | 0.617 | 11.30 |
| v63 | 51 | old | 1.355 | 1.033 | 0.642 | 11.25 |
| v69 | 52 | trimmed | 1.404 | 1.107 | 0.619 | 11.06 |
| v70 | 51 | trimmed | 1.379 | 1.089 | 0.620 | 11.17 |

- Settled readings (650-1250). The floor gains 0.06 in both runs; the total gains 0.04 on the pair mean (1.39 against
  1.354). Small, but both runs agree and the fix is a correction of a geometry fault, so it is adopted:
  `aero_anchor: v69_clip_rh15_52`. Benchmark gap 11.06 %.
- Both trimmed runs solved; neither of the two old-geometry runs at 53 mm did. A trimmed run at 53 mm or more has not
  been made yet, so the divergence fix is likely but not shown.
- The pair differs by 0.025, the old pair by 0.002: two pairs are too few to say whether the scatter has changed.
- Knock-on: with the higher aero level the front heave bump stop's 3 x bump load reached the 85 % shoulder
  (share 0.850). Stack resized from 5 sets of 2 discs to 7 sets of 3 (same disc): rate 3407 N/mm against 3333 asked,
  bump load now uses 55 % of travel, stack 41.7 mm long (length / diameter 1.3). All eight checks pass.

### More rake on the trimmed car (v71, 15 / 56 mm): not adopted

- Solved to 1250 iterations where the old geometry blew up at 53 and 56 mm (one run).
- Settled total 1.261 (floor 0.976, rear wing 0.642), gap 11.67 %, against 1.404 / 1.379 at 52 / 51 mm. The reading
  was still falling at the end (1.37 at 650, 1.16 at 1150, 1.00 at 1175; scatter 0.105, twice the usual), so the flow
  under the floor is not steady at this height. 52 mm stays; with v61 (60 mm, 1.150) the optimum is near 51-52 mm.

### Slot audit of the whole car (tools/slot_audit.py)

Probes the floor on a 40 mm grid and tests every other part for surface below the floor's underside or 1-8 mm above
its top. Result on the trimmed car (results/slot_audit.json):

- Under the floor: only the parts meant to be there (plank, diffuser fences, sidewall, floor corner and edge).
- Chassis: the survival cell's underside is 2 mm above the floor's top on the centreline and curves away to 14 mm at
  y = 200, from x = 880 to the engine cover at about 1780: a wedge-shaped slot along both sides. Not yet shown to cost
  anything. `body.chassis_seal` adds a sill that fills it (1.1 litres exposed); off until a CFD pair is run.
- Rear lower wishbone rear leg: 6-10 mm above the diffuser roof at its inboard end (x 3500-3540). Left as is.
- Sidepod and lower engine cover: flagged only where they sink into the floor skin as intended.

### Front flaps 6 / 8 deg on the trimmed car (v72): no lap gain, not adopted

- Settled total 1.502, the highest reading so far (front wing 0.587, floor 1.105, rear wing 0.630), scatter 0.037.
- Gap 11.04 % against 11.06 %: the extra 0.09 is all on the front axle (54 % front) and the lap model cannot use it.
  Same verdict as v64 on the old geometry. The front load is available whenever rear load is found to match it.
- The trimmed floor has now read 1.107, 1.089 and 1.105 in three runs at 51-52 mm (old geometry: 1.046, 1.033, 1.063).

### Chassis-to-floor sill (v73): no gain, left off

- Settled total 1.356 (floor 1.065, rear wing 0.635), gap 11.24 %, against 1.404 / 1.379 for the reference pair.
  Slightly lower, inside the scatter; the wedge under the chassis is not costing anything measurable. The switch
  stays off. One run only.

### Earlier-rising diffuser roof (v74): no gain, not adopted

- Roof 66 mm at XR - 600 against 53.5, same 240 mm exit; legal. Settled total 1.359 (floor 1.059, rear wing 0.635),
  gap 11.28 %, against 1.404 / 1.379. One run, slightly lower, inside the scatter: the parabolic roof stays.
- With v73 this is the second change in a row reading 1.36 with floor 1.06, against 1.10 for the three trimmed
  reference-shape runs. Body lift by strip (v69): sidepod tops -0.20, engine cover top -0.20, suspension roughly
  neutral. No single shape switch left in the model has moved the total by more than the scatter since the rake.

### Straight Mode on the same car as the corner anchor (v75): adopted, gap 11.20 %

| | v56 (15 / 45, old geometry) | v75 (15 / 52, trimmed) |
|---|---|---|
| Total ClA | 0.970 | 1.016 |
| CdA | 0.862 | 0.901 |
| Front share | 76.5 % | 72.1 % |
| Rear wing | 0.241 | 0.272 |

- Settled readings. The taller rear costs 0.04 of straight-line drag (+4.5 %). Drag saved by opening the wings is
  now 0.114 (1.015 -> 0.901, 11 %) instead of the 0.133 taken from the mixed pair.
- `aero_anchor_straight: v75_straight_rh15_52`. Benchmark gap 11.20 % (was 11.06 % with the mixed anchors): the
  earlier figure flattered the car by 0.14 pt because its straight-line drag came from a lower-rake car.
- One run. The front-heavy Straight Mode balance (72 %) is still not penalised by the lap model.

## Repeat of the reference case (v76): the reference is not a lucky reading

v76 is v69 again with nothing changed (trimmed car, 15 / 52 mm), run on to 1850 iterations and saved every 50.

| Window | Samples | Mean total ClA | Scatter of samples |
|---|---|---|---|
| 650 - 1250 | 12 | 1.399 | 0.059 |
| 1250 - 1850 | 12 | 1.399 | 0.047 |
| v69, 650 - 1250 | 25 | 1.404 | |

Parts over the whole run: front wing 0.495, floor 1.109, rear wing 0.615 (v69: 0.495, 1.107, 0.619).

- An identical case reproduces to 0.005, and the 600-iteration average does not drift between windows. The third window (to 2450) was not run: the two agree.
- So the 0.14 case-to-case scatter measured earlier is not solver noise. It comes from the mesh changing when the geometry moves (v70, 1 mm lower at the rear, reads 1.379).
- v73 (chassis sill, 1.356) and v74 (earlier roof, 1.359) are therefore real small losses of about 0.04, not unlucky draws.
- Limit: this says nothing about how right the absolute level is, only that the same mesh gives the same answer.

## Tyre ramp on the trimmed car (v77 + v78): adopted, gap 11.01 %

The ramp ahead of the rear tyre (`floor.tyre_ramp`), a single inconclusive run on the old geometry (v59), re-tested under the two-run rule.

| Run | Ride height | Total ClA | Floor | Rear wing | CdA | Matching reference |
|---|---|---|---|---|---|---|
| v77 | 15 / 52 | 1.469 | 1.168 | 0.627 | 1.033 | v69: 1.404, floor 1.107, CdA 1.015 |
| v78 | 15 / 51 | 1.448 | 1.123 | 0.648 | 0.996 | v70: 1.379, floor 1.089, CdA 1.004 |

- Gain of +0.065 and +0.069 on the two runs, against an identical-case repeat error of 0.005 (v76). Adopted: `aero_anchor: v77_clip_tyre_ramp`.
- Benchmark median gap 11.01 % (was 11.20 %). Front share 48 %. 24 tests pass.
- Open: the straight-line anchor (v75) is still the car without the ramp. v79 runs Straight Mode with it.

## Straight Mode on the car with the tyre ramp (v79): adopted, gap 10.88 %

| | v75 (no ramp) | v79 (ramp) |
|---|---|---|
| Total ClA | 1.016 | 1.036 |
| CdA | 0.901 | 0.862 |
| Floor | 1.052 | 1.074 |
| Rear wing | 0.272 | 0.257 |

- `aero_anchor_straight: v79_straight_ramp`, so both anchors are the same car again. Benchmark median gap 10.88 % (11.01 % with the mixed pair). 24 tests pass.
- Caution: the 4 % lower drag is one run. In corner trim the ramp added 2 % drag on both runs, so part of this drop may be mesh scatter. A repeat 1 mm apart would settle it.

## Lower floor mouth on the current car (v80): not adopted

`floor.tunnel_lead: [660, 70]` (leading edge 70 mm instead of 100) on the trimmed car with the tyre ramp, 15 / 52 mm.

| | v77 (100 mm) | v80 (70 mm) |
|---|---|---|
| Total ClA | 1.469 | 1.438 |
| Floor | 1.168 | 1.138 |
| Rear wing | 0.627 | 0.614 |
| CdA | 1.033 | 1.027 |

A loss of 0.03, all in the floor, the same direction as the single run on the old geometry (v55). One run, but there is no gain to confirm. The 100 mm mouth stays.

## Sidepod top falling away earlier (v81): not adopted

Pod top 530 / 400 / 220 mm at x 2050 / 2300 / 2900 (was 555 / 465 / 265), on the current car.

| | v77 | v81 |
|---|---|---|
| Total ClA | 1.469 | 1.420 |
| Rear wing | 0.627 | 0.554 |
| Floor | 1.168 | 1.163 |
| Body | -0.349 | -0.339 |
| CdA | 1.033 | 1.000 |

The body lift barely moved (+0.01) and the rear wing lost 0.07: the steeper downwash lowers the angle of the air reaching the wing. Lap gap on the same basis 11.06 % against 11.01 %. Not adopted.

## What the lap model wants (sweep on the current car)

- Corner balance: lap time is flat between 48 % and 50 % front and rises either side (+0.21 % at 44 %, +0.18 % at 52 %). The car is at 48 %, so new load has to arrive roughly half on each axle. This is why the front-flap load (+0.09 at the front, v72) bought no lap time.
- Drag: -0.05 CdA is worth 0.18 % in Straight Mode and 0.14 % in Corner Mode.
- Straight Mode balance and downforce: no effect in this model (limit of the model, not a finding about the car).

## Wider tyre ramp (v82): not adopted

Ramp inner edge moved inboard from y 360 to 280 mm.

| | v77 (360) | v82 (280) | v69 (no ramp) |
|---|---|---|---|
| Total ClA | 1.469 | 1.411 | 1.404 |
| Floor | 1.168 | 1.110 | 1.107 |
| Rear wing | 0.627 | 0.622 | 0.619 |
| CdA | 1.033 | 1.004 | 1.015 |

The extra 80 mm of ramp inboard removes the whole floor gain: the floor reads as it does with no ramp. The ramp's gain is therefore sensitive to its width, and the inboard part appears to block air that the diffuser's upper side needs. v83 narrows it to 440 mm to see the trend from the other side.

## Narrower tyre ramp (v83): no change, 360 mm stays

| Ramp inner edge | Total ClA | Floor | CdA | Lap gap, same basis |
|---|---|---|---|---|
| 280 mm (v82) | 1.411 | 1.110 | 1.004 | 11.02 % |
| 360 mm (v77, adopted) | 1.469 | 1.168 | 1.033 | 10.88 % |
| 440 mm (v83) | 1.445 | 1.149 | 1.017 | 10.90 % |

Narrowing loses 0.02 of downforce and 0.016 of drag: the same lap time within 0.02 points. The adopted width sits at the top of a flat curve; the ramp is done.

## Rear wheel lip winglets on the current car (v84): not adopted

| | Total ClA | Floor | Rear wing | Winglets | CdA | Front share | Lap gap, same basis |
|---|---|---|---|---|---|---|---|
| v77 (current car) | 1.469 | 1.168 | 0.627 | none | 1.033 | 48 % | 10.88 % |
| v84 (+ winglets) | 1.207 | 0.984 | 0.546 | 0.014 | 0.982 | 57 % | 12.21 % |

The winglets carry almost nothing themselves (0.014) and cost the floor 0.18 and the rear wing 0.08. The flow also stops being steady: the reading swings between 1.14 and 1.42 over the averaging window (standard deviation 0.10, against about 0.02 for v77). The pair sits in the air leaving the tyre ramp and the diffuser's outer edge and breaks it up. As drawn they are a clear loss, far outside the case-to-case scatter, so no second run is needed. The rules expect a rear lip (C3.14.3), so the part stays open: a version further inboard and higher, out of the ramp's outflow, is a later candidate.

## Straight Mode repeated one millimetre lower (v85): the drag drop holds

| | Ride height | Total ClA | Floor | Rear wing | CdA |
|---|---|---|---|---|---|
| v75 (no tyre ramp) | 15 / 52 | 1.016 | 1.052 | 0.272 | 0.901 |
| v79 (ramp, straight anchor) | 15 / 52 | 1.036 | 1.074 | 0.257 | 0.862 |
| v85 (ramp) | 15 / 51 | 1.104 | 1.117 | 0.286 | 0.877 |

Two runs with the ramp read 0.862 and 0.877, both below the 0.901 without it. The drop in straight-line drag with the ramp is therefore real, about 3 % rather than the 4 % of the single run. The mean of the two (0.870) is 0.008 above the anchor, worth about 0.03 points of lap gap: the anchor stays on v79 and the 10.88 % is not flattered by more than that. Downforce in Straight Mode is less steady than in corner trim (standard deviation about 0.1) and has no effect in the lap model.

## Steeper front flaps on the car with the tyre ramp (v86): more load, same lap time

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap, same basis |
|---|---|---|---|---|---|---|---|
| v77 (flaps 4 / 5.5 deg) | 1.469 | 0.495 | 1.168 | 0.627 | 1.033 | 48 % | 10.88 % |
| v86 (flaps 6 / 8 deg) | 1.551 | 0.587 | 1.167 | 0.609 | 1.009 | 53 % | 10.85 % |

The flaps add 0.09 at the front wing and take nothing from the floor; total downforce is the highest settled reading so far and drag is 0.024 lower. The lap model gives back almost all of it because the front share moves from 48 % to 53 %, outside the 48-50 % it wants. A gain of 0.03 points on one run is not an adoption. v87 tries flaps half-way (5 / 6.75 deg): about half the load at a front share near 50 %, where the balance penalty should be small. The full 6 / 8 setting becomes usable as soon as something adds 0.08 or more at the rear axle.

## Front flaps half-way (v87): small gain on one run, second run started

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap, same basis |
|---|---|---|---|---|---|---|---|
| v77 (flaps 4 / 5.5 deg) | 1.469 | 0.495 | 1.168 | 0.627 | 1.033 | 48 % | 10.88 % |
| v87 (flaps 5 / 6.75 deg) | 1.488 | 0.539 | 1.136 | 0.635 | 1.022 | 49 % | 10.79 % |
| v86 (flaps 6 / 8 deg) | 1.551 | 0.587 | 1.167 | 0.609 | 1.009 | 53 % | 10.85 % |

The front wing responds in proportion (+0.044 for half the flap) and the front share lands at 49 %, inside the window the lap model wants. The floor reads 0.03 lower than on either neighbour, which is within the case-to-case scatter, so the total is up by only 0.02. The lap gap improves by 0.09 points, which is small enough that it needs the second run: v88 repeats the setting at 15 / 51 for comparison with v78.

## Front flaps half-way confirmed (v88): adopted, gap 10.79 %

| Rear ride height | Flaps 4 / 5.5 deg | Flaps 5 / 6.75 deg | Change in total ClA | Lap gap before -> after |
|---|---|---|---|---|
| 52 mm | v77: 1.469 | v87: 1.488 | +0.019 | 10.88 -> 10.79 % |
| 51 mm | v78: 1.448 | v88: 1.548 | +0.100 | 10.82 -> 10.61 % |

Both pairs improve, the front wing reads the same in both (0.539, 0.540) and the front share is 49-50 %. The flaps are adopted in `car.yaml`; the corner anchor moves to v87 (the run at the reference ride height), so the benchmark gap is 10.79 %. Straight Mode has its own flap setting and is unchanged (anchor v79). Tests: 24 pass.

The two runs at 51 mm both read a better lap gap than their partners at 52 mm (10.82 against 10.88, 10.61 against 10.79). v89 runs the adopted car at 50 mm to see whether the reference ride height should move down.

## Rear ride height on the adopted car (v89): reference moves to 15 / 51, gap 10.65 %

| Rear ride height | Run | Total ClA | Floor | Rear wing | CdA | Front share | Lap gap (straight anchor v79) |
|---|---|---|---|---|---|---|---|
| 52 mm | v87 | 1.488 | 1.136 | 0.635 | 1.022 | 49 % | 10.79 % |
| 51 mm | v88 | 1.548 | 1.185 | 0.639 | 1.014 | 50 % | 10.61 % |
| 50 mm | v89 | 1.552 | 1.224 | 0.633 | 1.024 | 50 % | 10.60 % |

Two neighbouring ride heights agree at 1.55 and the run at 52 mm is the low one, through the floor. The reference ride height moves to 15 / 51: it has a good reading on each side one millimetre away. The corner anchor is v88. So that both anchors are at the same ride height, the Straight Mode anchor moves to v85 (15 / 51, CdA 0.877 against 0.862 for v79), which costs 0.04 points. Benchmark gap on that matched basis: 10.65 %. Tests: 24 pass. The queue's default ride height is now 15 / 51.

Not re-derived: the static ride heights and plank clearance at top speed for a 51 mm rear (open item carried from 15 / 52).

## Front 2 mm higher (v90): no gain, front stays at 15 mm

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap |
|---|---|---|---|---|---|---|---|
| v88 (15 / 51, reference) | 1.548 | 0.540 | 1.185 | 0.639 | 1.014 | 50 % | 10.65 % |
| v90 (17 / 51) | 1.529 | 0.532 | 1.181 | 0.626 | 0.991 | 51 % | 10.70 % |

Raising the front does not feed the floor: the air at the mouth is unchanged (outer energy 0.38) and the floor reads the same. Downforce is 0.02 lower and drag 0.02 lower, which the lap model scores as 0.05 points worse: inside the scatter, so no change. v91 runs 13 / 51 to close the question from the other side.

## Front 2 mm lower (v91): the floor stalls. Front stays at 15 mm; margin noted

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap |
|---|---|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.546 | 0.925 | 0.602 | 1.011 | 52 % | 12.15 % |
| v88 (15 / 51, reference) | 1.548 | 0.540 | 1.185 | 0.639 | 1.014 | 50 % | 10.65 % |
| v90 (17 / 51) | 1.529 | 0.532 | 1.181 | 0.626 | 0.991 | 51 % | 10.70 % |

At 13 mm the front wing gains almost nothing (+0.006) and the floor loses 0.26; the flow is unsteady and still falling at the end of the window (1.27 down to about 1.1). The front ride height therefore has a flat top from 15 to 17 mm and a cliff 2 mm below the reference. This is a robustness problem, not only a setup result: under braking the front drops by several millimetres (the heave stop engages 3.5 mm below static), so the car as drawn would lose a fifth of its downforce at the start of every braking zone. The lap model does not see this because it uses one aero map point per mode. Open item: either run the front at 17 mm (0.05 points slower on the model, 4 mm of margin) or find what stalls at 13 mm (the floor mouth is the suspect: lead edge height 100 mm at x 660) and cure it.

## Higher floor mouth at 13 / 51 (v92): not the cause of the stall

| | Total ClA | Floor | Mouth energy inner / outer |
|---|---|---|---|
| v91 (13 / 51, mouth 100 mm) | 1.170 | 0.925 | 0.59 / 0.35 |
| v92 (13 / 51, mouth 115 mm) | 1.202 | 0.952 | 0.67 / 0.28 |
| v88 (15 / 51, mouth 100 mm) | 1.548 | 1.185 | 0.63 / 0.42 |

Lifting the mouth's leading edge does not bring the floor back. The strip loads show where the loss is: with the front at 13 mm the underside loses load along its whole length, starting at the throat (inner strips at the throat 0.124 / 0.150 fall to 0.079 / 0.099, outer strips 0.073 / 0.069 to 0.030 / 0.040) and the diffuser strips are roughly halved. The ground clearance of the throat changes by under 2 mm between the two heights, far too little to choke it, so the likely cause is the air arriving from the front wing and front wheel: the outer side of the mouth is weaker in both stalled runs (0.35 and 0.28 against 0.42). v93 runs 14 / 51 to find where between 13 and 15 mm the floor lets go.

## Front 1 mm lower (v93): the floor already lets go. The reference sits on the edge

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap | Mouth energy inner / outer |
|---|---|---|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.546 | 0.925 | 0.602 | 1.011 | 52 % | 12.15 % | 0.59 / 0.35 |
| v93 (14 / 51) | 1.208 | 0.540 | 0.968 | 0.581 | 1.008 | 53 % | 12.08 % | 0.67 / 0.40 |
| v88 (15 / 51, reference) | 1.548 | 0.540 | 1.185 | 0.639 | 1.014 | 50 % | 10.65 % | 0.63 / 0.42 |
| v90 (17 / 51) | 1.529 | 0.532 | 1.181 | 0.626 | 0.991 | 51 % | 10.70 % | |

At 14 mm the run starts near 1.35 and decays through the averaging window to about 1.13 at the end, the same end state as 13 mm. The cliff is therefore between 14 and 15 mm: the reference has under 1 mm of margin. Two corrections to the earlier reading follow. First, the air at the mouth is as good at 14 mm as at the reference (0.67 / 0.40 against 0.63 / 0.42), so weak air from the front wing and wheel is not the cause; that suspicion from v92 is withdrawn. Second, the loss again starts at the throat (strips 3 and 4: 0.197 / 0.218 at the reference, 0.129 / 0.149 at 14 mm), where the ground gap is about 27 mm at the reference and 26.5 mm at 14 mm. A 2 % change in gap should not stall a floor, which points to a flow that is only marginally attached at the reference: the flat throat sits at the reference plane from x 1150 to 2000 and the ground gap is smallest at its front edge.

Consequence: 10.65 % is measured at a point with no margin. Until the cause is cured the honest robust figure is the 17 mm one (10.70 %). v94 tests the ground-gap explanation directly: the car at 13 / 51 with the throat roof raised 2 mm, which restores the throat gap of the reference while keeping the lower front wing and nose. If the floor comes back, the cure is a slightly higher throat; if not, the cause is the attitude of the front of the car.

## Raised throat at 13 / 51 (v94): not the cure. The mesh under the plank is the new suspect

| | Total ClA | Floor | Rear wing | CdA | Lap gap |
|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.925 | 0.602 | 1.011 | 12.15 % |
| v94 (13 / 51, throat roof +2 mm) | 1.179 | 0.931 | 0.604 | 1.015 | 12.10 % |
| v88 (15 / 51, reference) | 1.548 | 1.185 | 0.639 | 1.014 | 10.65 % |

Restoring the tunnel throat's ground gap does not bring the floor back, and the run is still falling at the end of the window (about 1.0). Three physical explanations have now failed (mouth height v92, air at the mouth v93, throat gap v94), and a cliff inside 1 mm of ride height is not what a real floor does. The meshes were therefore compared (`cell count in the lowest 45 mm, per 7.8 mm column`):

| Under the plank (y 0 to 0.1 m), x from 1.10 to 1.55 m | cells across the gap |
|---|---|
| v90 (17 mm, healthy) | 2.0, 3.0, 3.0 |
| v88 (15 mm, healthy) | 2.1, 2.2, 3.0 |
| v91, v94 (13 mm, stalled) | 2.1, 2.0, 2.5 |

The gap under the plank is resolved by only two or three 7.8 mm cells, and lowering the front by 1 to 2 mm takes a further stretch from three cells to two. Two cells with wall functions on both walls cannot carry the flow under the plank, so the cliff may be numerical: the mesh, not the car. This is an inference from the cell counts; v95 tests it by repeating 13 / 51 with 3.9 mm cells in the lowest 50 mm under the hull (`hull_level=6`, now a queue option). If the floor comes back, every absolute floor number so far carries this under-resolution, and the reference must be repeated on the finer mesh before anything else is compared.

## Finer mesh under the hull at 13 / 51 (v95): the floor still stalls. The mesh suspicion is withdrawn

| | Cells | Total ClA | Floor | Rear wing | CdA | Lap gap |
|---|---|---|---|---|---|---|
| v91 (13 / 51, standard mesh) | 3.12 M | 1.170 | 0.925 | 0.602 | 1.011 | 12.15 % |
| v95 (13 / 51, 3.9 mm cells under the hull) | 4.04 M | 1.143 | 0.905 | 0.575 | 1.011 | 12.43 % |
| v88 (15 / 51, reference, standard mesh) | 3.12 M | 1.548 | 1.185 | 0.639 | 1.014 | 10.65 % |

With twice the resolution in the lowest 50 mm under the hull the floor stalls in the same way: the run starts near 1.35, decays between iterations 750 and 900 and ends near 1.05. The cell count under the plank is therefore not what makes the floor let go at 13 mm, and the suspicion raised after v94 is withdrawn. The stall below 15 mm stands as a property of the model of this car.

What is not yet known is whether the healthy state at 15 mm survives the finer mesh. All stalled runs begin near 1.3 to 1.4 and collapse only after some 800 iterations, so the reference could be the same flow sitting just on the attached side. v96 repeats the reference (15 / 51) on the fine mesh. If it holds, the cliff is real and sits between 14 and 15 mm; if it stalls too, 10.65 % was measured on a state the finer mesh does not support and the benchmark figure must be restated.

## Reference on the finer mesh (v96): it holds. The cliff between 14 and 15 mm is real in the model

| | Mesh | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap |
|---|---|---|---|---|---|---|---|---|
| v88 (15 / 51) | standard, 3.12 M | 1.548 | 0.540 | 1.185 | 0.639 | 1.014 | 50 % | 10.65 % |
| v96 (15 / 51) | fine under the hull, 4.04 M | 1.498 | 0.543 | 1.140 | 0.628 | 1.019 | 51 % | 10.94 % |
| v95 (13 / 51) | fine under the hull, 4.04 M | 1.143 | 0.545 | 0.905 | 0.575 | 1.011 | 55 % | 12.43 % |

The reference stays healthy and steady on the fine mesh (1.39 to 1.56 through the window, no decay). The finer mesh reads 0.05 less downforce (floor 0.045), worth 0.29 points of lap gap; that is inside the scatter seen when a mesh changes, so the benchmark stays on the standard mesh at 10.65 % and the fine-mesh figure is recorded as its mesh sensitivity. The stall at 13 and 14 mm is on both meshes, so it is a property of this model of the car.

What the pictures show: the energy-loss maps of v95 and v96 are almost the same, so the stalled floor is not a large separation shedding dead air. The whole underside simply runs at a higher pressure, with the suction peaks at the two corners of the mouth much weaker: less air is passing under the floor. The mouth receives the same air in both cases (energy 0.86 / 0.61 against 0.85 / 0.62). That points at the pump, the diffuser: its roof rises to 240 mm at the exit from a throat gap of about 27 mm, an expansion of roughly eight to one, far more than a diffuser can hold without help, so it is plausible that it is only just attached at the reference and lets go when the feed drops slightly. This is an inference. v97 tests it: the 13 / 51 car with the diffuser roof scaled down to a 200 mm exit. If the floor holds, the diffuser was over-expanded and the right exit height is a trade between peak load and margin.

## Smaller diffuser at 13 / 51 (v97): not the cure either. Guessing stops; the flows will be compared directly

| | Total ClA | Floor | Rear wing | CdA | Lap gap |
|---|---|---|---|---|---|
| v91 (13 / 51, exit 240 mm) | 1.170 | 0.925 | 0.602 | 1.011 | 12.15 % |
| v97 (13 / 51, exit 200 mm) | 1.068 | 0.835 | 0.594 | 1.003 | 12.70 % |
| v88 (15 / 51, reference) | 1.548 | 1.185 | 0.639 | 1.014 | 10.65 % |

The smaller diffuser itself works (its last four strips carry 0.043 to 0.045, close to the reference's 0.05 to 0.06, against 0.024 in v91) but the front half of the floor is as weak as in every stalled run (throat strips 0.119 / 0.132 against 0.197 / 0.218). So the diffuser is not what lets go first: the loss starts at the mouth and throat and the diffuser follows. Four single-cause explanations have now been tested and rejected (mouth height v92, air at the mouth v93, throat gap v94, mesh v95, diffuser v97). One more observation is common to all stalled runs: the body's lift grows by about 0.06 and the first floor strip behind the mouth falls to a third.

Change of method: instead of a fifth guess, v98 runs the adopted car at 16 / 51 and keeps its flow field, and the stalled field of v97 is kept too, so the two can be compared cell by cell around the nose, the bib and the mouth.

## 16 / 51 (v98) and the flow comparison: the front wheel's wake is what the stalled floor swallows. Reference moves to 16 / 51

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front share | Lap gap |
|---|---|---|---|---|---|---|---|
| v93 (14 / 51) | 1.208 | 0.540 | 0.968 | 0.581 | 1.008 | 53 % | 12.08 % |
| v88 (15 / 51) | 1.548 | 0.540 | 1.185 | 0.639 | 1.014 | 50 % | 10.65 % |
| v98 (16 / 51) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v90 (17 / 51) | 1.529 | 0.532 | 1.181 | 0.626 | 0.991 | 51 % | 10.70 % |

16 mm is as healthy as 15 and 17 (steady, 1.50 to 1.63 through the window). The three are equal inside the scatter, so the choice between them is made on margin: the reference moves to 16 / 51 (anchor v98, benchmark 10.63 %), which puts 2 mm instead of 1 mm between the car and the stall. The Straight Mode anchor stays v85 (15 / 51).

Flow comparison (`tools/field_stations.py`, healthy v98 against stalled v97; speeds as a fraction of car speed, energy as total-pressure coefficient):

| Station | Healthy (16 mm) | Stalled (13 mm) |
|---|---|---|
| Up to 0.4 m behind the front axle, all boxes | same | same |
| 0.6 to 0.8 m, outer half ahead of the mouth (y 0.45 to 0.8) | reversed air, speed -0.15 to +0.08, energy -0.2: the wheel's wake sits here as a closed pocket | moving rearwards at +0.08 to +0.26 and downwards (-0.14 to -0.25): the wake is being drawn towards the floor |
| 0.6 to 0.8 m, inner half | flows outwards at 0.15 to 0.41, energy 0.81 at 0.8 m | outwards only -0.04 to 0.22, energy 0.62 |
| 1.5 m, outer half of the tunnel near the ground | speed 0.92, energy 0.57 | speed 0.61, energy 0.19 |
| 1.2 m, pressure under the plank / inner tunnel | -1.45 / -1.03 | -1.03 / -0.54 |

So the two states differ in where the front wheel's wake goes. In the healthy flow the air ahead of the mouth sweeps outwards and holds the wake outboard as a closed pocket; the tunnel's outer half then runs on good air. In the stalled flow that outward sweep is weak, the wake is drawn down and in, and the outer half of the tunnel runs on air with a third of the energy. The floor's own suction and the outward sweep feed each other, which is why the change is a switch and not a slope. Nothing upstream of 0.4 m differs, so the front wing's own flow is not visibly changed; what tips the balance at the lower front height is still not identified.

v99 separates the two parts that move with ride height: the car at 13 / 51 with the front wing raised 2.6 mm (back to the height above ground it has at 15 mm). If the floor holds, the trigger is the wing's ground clearance; if it stalls, the trigger is the floor and bib themselves, and the cure is a device that pushes the wheel wake outboard (the board slats ahead of the mouth).

## Front wing raised at 13 / 51 (v99): the floor still stalls. The trigger is the floor's own front end

| | Total ClA | Front wing | Floor | Rear wing | Lap gap |
|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.546 | 0.925 | 0.602 | 12.15 % |
| v99 (13 / 51, front wing +2.6 mm) | 1.134 | 0.541 | 0.915 | 0.575 | 12.40 % |
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 10.63 % |

With the wing back at the ground clearance it has on the healthy car the floor stalls exactly as before (decay from 1.35 to about 1.05). The wing's height is therefore not the trigger. What is left that moves with ride height is the floor's own front end: the boards and slats behind the front tyre, the foot plate and the mouth. The flow comparison says the healthy state depends on an outward sweep ahead of the mouth that keeps the wheel wake outboard, and the present slats are near-horizontal plates that lift air but do not turn it outwards (C3.5.5 c forbids outward-facing surfaces behind X = 825, which is why the earlier vanes were removed).

v100 tries the one legal way to add outward turning: an upright vane in the 175 mm ahead of X = 825 where that rule does not apply (`floor.board_fore_vane`, tried once on the coarse mesh at 20 / 45 as cv45 without a clear answer), on the stalled 13 / 51 car. If the floor holds at 13 mm the vane is a cure and is then run at the reference for its cost.

## Upright fore vane at 13 / 51 (v100): no cure, slightly worse

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.546 | 0.925 | 0.602 | 1.011 | 52 % | 12.15 % |
| v100 (13 / 51, fore vane) | 1.123 | 0.545 | 0.829 | 0.620 | 0.982 | 47 % | 12.10 % |
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |

The floor stalls with the vane as well (history 1.19 to 1.31 until iteration 1025, then 0.93 to 1.14), and the first six floor strips carry less than without it (0.376 against 0.506). The stations show why: at 0.6 m behind the front axle the air in the tunnel's inner half now moves inwards (-0.11) instead of outwards, and the outer half at 1.5 m still runs at energy 0.27. A single upright vane in the 175 mm the rules leave open blocks the mouth more than it turns the wake. It is not adopted and not run at the reference.

Ruled out so far as the trigger or cure at 13 mm: mouth height (v92), mouth inflow (v93), throat gap (v94), mesh (v95), diffuser size (v97), front wing height (v99), fore vane (v100). v101 is an ablation rather than another cure guess: the 13 / 51 car with the slats and the foot plate behind the front tyre removed (`devices_off`). If the floor holds without them, they are the trigger and get redesigned; if it stalls the same way, the cause is the bare floor's front edge and tunnel entry at that height.

## Slats and foot plate removed at 13 / 51 (v101): they are not the trigger, they are what holds the floor up

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v91 (13 / 51) | 1.170 | 0.546 | 0.925 | 0.602 | 1.011 | 52 % | 12.15 % |
| v101 (13 / 51, slats and foot plate off) | 0.760 | 0.544 | 0.517 | 0.593 | 1.010 | 51 % | 13.65 % |
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |

Without the parts behind the front tyre the floor loses a further 0.41 and never climbs at all (0.64 to 0.91 through the whole run; the first two strips carry lift). So these parts are not what trips the stall; even in the stalled state they supply almost half of the floor's load. Read with the flow comparison, the picture is now consistent: the floor works only as far as the slats keep the front wheel's wake out of the tunnel, and at 13 to 14 mm the present slats no longer manage it fully. The stall is a shortfall of wake control, not a fault of one surface.

That turns the question from "what trips it" to "how much wake control is there", which also bears on the reference: stronger slats could add both margin and load at 16 mm. v102 runs the reference (16 / 51) with each slat's rise increased by 20 mm (`board_slats: [[110, 90], [210, 110], [310, 130]]`).

## Research: how the 2026 teams control the front wheel's wake (published coverage, paraphrased; not yet checked line by line)

Sources: The Race (Mark Hughes on 2026 design differences; Gary Anderson on the McLaren, the Mercedes test package and the Ferrari upgrade; the McLaren / Mercedes / Red Bull comparison), PlanetF1 (McLaren MCL40), Motorsport Magazine (2026 rules preview; September 2026 piece on rake and the 2027 plank change). No ride heights in mm, rake angles or a reliable floor / wing split were found.

| What the teams do | Our car | Candidate run |
|---|---|---|
| Three horizontal board elements; the gaps between them make the outwash the rule's 15 degree in-wash alignment was meant to stop. Ferrari added a small gurney on the middle element | three slats, plain trailing edges | gurney on the middle slat; gap study |
| Horizontal fin on the outside of the front wing endplate pushes air down into the tyre squirt; vanes under the footplate condition what still goes inboard | none | endplate fin |
| Inner face of the front brake duct works as a wall holding air spilling off the tyre; Mercedes slimmed the duct to feed the floor | drum deflector listed as open, never modelled | drum deflector / duct wall |
| Deep sidepod undercut draws air off the boards along the floor edge | ramp not re-tested since the floor changed | sidepod undercut re-test |
| Raised forward floor edge (Ferrari), wedge-shaped front floor (Red Bull, Mercedes), small ramps beside the front skid (McLaren, said to allow a lower front ride height) | flat entry with a 100 mm lead | wedge / ramps at the mouth |
| Diffuser-wall "mousehole" on three of the four top cars | none | mousehole |
| Front ride height drops heavily under braking; most teams added anti-dive | anti-dive not reviewed against the 2 mm stall margin | suspension review |

Two points to verify against the regulation text before use: the stated limit of three board elements, and a reported 2027 change moving the plank's leading edge back 300 mm (which would allow more rake).

## Slats with 20 mm more rise at the reference (v102): no change in load, slightly less drag. Not adopted

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v102 (slat rise +20 mm) | 1.555 | 0.534 | 1.201 | 0.627 | 1.004 | 50 % | 10.60 % |

Steady run (1.45 to 1.62). The floor's strips are the same as the reference to within 0.01 each; the differences (floor -0.024, body lift 0.03 smaller, drag -0.015) are inside the case-to-case scatter. At the healthy height the slats already do their job and steeper ones add nothing, so the setting stays. Whether steeper slats move the stall height is a separate question and not yet run.

v103 runs the reference with a 10 mm gurney on the trailing edge of each slat (`floor.slat_gurney`), the detail Ferrari added in 2026.

## Gurneys on the slats at the reference (v103): neutral. Not adopted

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v102 (slat rise +20 mm) | 1.555 | 0.534 | 1.201 | 0.627 | 1.004 | 50 % | 10.60 % |
| v103 (10 mm gurney on each slat) | 1.531 | 0.534 | 1.181 | 0.623 | 0.978 | 51 % | 10.61 % |

Steady run (1.47 to 1.59). Two different ways of making the slats work harder give the same answer: at the healthy height the load does not move outside the scatter, and drag reads a little lower each time (-0.015, -0.041), mostly on the rear wheel, which is the least repeatable part. The slats are saturated at the reference: they either keep the wake out (16 mm) or they do not (13 mm), and trimming them is not where load is found. Slat tuning stops here.

v104 re-tests the sidepod undercut on today's floor (pod underside raised to 150 / 130 / 100 mm at the first three stations). It lost heavily in the quick-mesh era (0.77 and 0.85 against 1.03) on a floor that no longer exists, and the 2026 coverage describes the undercut as what draws air off the boards along the floor edge.

## Sidepod undercut on today's floor (v104): loses 0.10. Not adopted

| | Total ClA | Front wing | Floor | Body | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|---|
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | -0.35 | 0.611 | 1.019 | 51 % | 10.63 % |
| v104 (pod underside 150 / 130 / 100 mm) | 1.458 | 0.536 | 0.966 | -0.243 | 0.672 | 0.999 | 49 % | 10.87 % |

Steady run (1.37 to 1.53). The undercut does what the coverage says for the body and wing (body lift 0.10 smaller, rear wing +0.06), but the floor loses 0.26: its underside carries less in every strip from the mouth to mid-car (first six strips 0.63 against 0.74), and the bookkeeping moves some pod-underside pressure off the floor's top. Net -0.10, the same sign as the quick-mesh tests. On this car the pod sitting on the floor is part of what seals the floor edge; an undercut would need a sealed floor edge (edge wing / raised edge) first. Not adopted.

Three reference-height changes from the research list (steeper slats, gurneys, undercut) have now given nothing. The remaining items need parts the model does not have: front brake drum / scoop / deflector bodywork (no reference volume extracted yet), the endplate fin, the diffuser-wall cut-out. Those are being built next. Meanwhile v105 answers the open slat question at no code cost: the steeper slats of v102 at 14 / 51, to see whether they move the stall height.

## Gap found in the rule audit: the front wheel bodywork (C3.14) is missing from the car

Reading C3.14 for the "brake-duct wall" of the 2026 coverage shows it is not optional detail but prescribed bodywork that our front wheel does not have:

| Part | Rule | Status on the rules | On our car |
|---|---|---|---|
| Front Drum | C3.14.2, made to FIA surface RS-FWH-DRUM | mandatory | wheel modelled as a closed cylinder |
| Front Drum Rear Deflector | C3.14.7, FIA surface RS-FWH-RDEF plus a leading edge in RV-FWH-RDEF, at most 15 mm thick | mandatory | absent |
| Front Scoop | C3.14.4, inside RV-FWH-SCO | mandatory | absent |
| Front Lip | C3.14.3, inside RV-FWH-LIP | optional | absent |
| Front Drum Front Deflector | C3.14.6, within a 150 x 45 x 25 mm cuboid below the wheel centre | optional | absent |

The FIA surfaces and volumes are CAD files (FIA-LEG-0141, -0171, -0172, -0207, -0208) that are not public, so the exact shapes cannot be reproduced; only the text limits can. A stand-in for the Rear Deflector is now in the CAD (`wheels.front_rear_deflector`: an 8 mm plate carried by the upright 25 mm inboard of the tyre, from the axle line to 420 mm behind it, from 50 mm above the ground to 250 mm above the wheel centre). It is labelled as a stand-in, counted with the body in the CFD (stationary), and is the next run at the reference after v105.

## Steeper slats at 14 / 51 (v105): the floor still stalls

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v93 (14 / 51) | 1.208 | 0.540 | 0.968 | 0.581 | 1.008 | 53 % | 12.08 % |
| v105 (14 / 51, slat rise +20 mm) | 1.234 | 0.540 | 0.981 | 0.599 | 1.013 | 52 % | 11.92 % |

Same decay as before (1.41 down to 1.11 to 1.20). Steeper slats do not move the stall height. With v102 and v103 this closes the slat question: they neither add load at 16 mm nor margin at 14 mm.

v106 runs the reference with the stand-in Front Drum Rear Deflector (`wheels.front_rear_deflector: [0, 420, -310, 250, 25, 8]`).

## Stand-in Front Drum Rear Deflector, full height (v106): puts the 16 mm floor into the stalled state. Stand-in shape rejected

First pass only (650 iterations, not settled: the reading is already 0.4 below every healthy first pass and the flow field shows why, so the machine time went to the next shape instead): total 1.129, floor 0.918, body -0.495.

Stations at 650 against the settled reference: with the plate the air between the tyre and the floor mouth no longer sweeps outwards (0.6 to 0.8 m, inner half: -0.07 to +0.25 against +0.15 to +0.41), the reversed pocket behind the wheel is gone (outer half moving rearwards at 0.2 to 0.4 instead of -0.15 to +0.08), and the tunnel's outer half at 1.5 m runs at energy 0.06 against 0.57. A plate from 50 mm above the ground walls off exactly the cross-flow the healthy floor depends on. That is the stalled state, produced at 16 mm by a part.

Two lessons. The outward sweep behind the front tyre near the ground is confirmed as the mechanism from the other side: block it and the floor stalls. And the stand-in was the wrong shape: C3.14.7 b iii says the deflector's leading edge must hide RS-FWH-TOP from inboard, which places the real part at the top of the wheel, not near the ground. v107 runs an upper-only plate (from 50 mm to 340 mm above the wheel centre).

## Stand-in Front Drum Rear Deflector over the top of the wheel (v107): floor +0.16, total +0.10, balance moves forward

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v98 (16 / 51, reference) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v107 (upper deflector plate) | 1.662 | 0.539 | 1.384 | 0.565 | 1.040 | 53 % | 10.65 % |

The plate (8 mm, 25 mm inboard of the tyre, from the axle line to 420 mm behind it, 50 to 340 mm above the wheel centre) raises the floor's underside load in every strip from the mouth to mid-car (first six strips 0.845 against 0.742) and the mouth's outer energy from 0.43 to 0.49: it keeps the upper part of the wheel wake from spilling inboard over the boards while leaving the cross-flow near the ground free. It is the largest floor gain since the tyre ramp.

Cautions. The history falls through the window (1.78 to 1.86 at the start, 1.58 to 1.64 over the last 250 iterations), so the settled mean of 1.662 flatters it; about 1.60 is the safer reading, still +0.04 to +0.10. The rear wing loses 0.05 and drag rises 0.02, so the balance goes to 53 % front, past the lap model's optimum (48 to 50 %), and the lap gap does not move. And the shape is a stand-in for an FIA surface we do not have.

Next: v108 repeats it at 17 / 51 (the confirmation run, against v90's 1.529); if the floor gain repeats, the front flaps are trimmed to bring the balance back and turn the load into lap time.

## Upper deflector confirmed at 17 / 51 (v108): floor gain repeats, part adopted as a stand-in; balance now the problem

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v90 (17 / 51, no deflector) | 1.529 | 0.532 | 1.181 | 0.626 | 0.991 | 51 % | 10.70 % |
| v108 (17 / 51, upper deflector) | 1.632 | 0.534 | 1.388 | 0.538 | 1.040 | 55 % | 10.91 % |
| v98 (16 / 51, no deflector) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v107 (16 / 51, upper deflector) | 1.662 | 0.539 | 1.384 | 0.565 | 1.040 | 53 % | 10.65 % |

The floor gains 0.21 at 17 mm and 0.16 at 16 mm, and the total gains 0.10 on both: two runs 1 mm apart, so the part meets the adoption rule and `wheels.front_rear_deflector` is now set in car.yaml (labelled as a stand-in for the FIA surface RS-FWH-RDEF, which is not public). v108 does not drift the way v107 did (the history stays between 1.51 and 1.77 with no trend; standard deviation 0.063).

What it costs, the same in both runs: the rear wing loses 0.05 to 0.09 and drag rises 0.02 to 0.05, so the front share goes to 53 to 55 % and the lap gap is no better (10.65 %) or worse (10.91 %). The reference anchor therefore stays at v98 until a balanced version exists. The load is on the car; it is in the wrong place.

Next: v109 = the deflector at 16 / 51 with the front flaps back at 4 / 5.5 deg (from 5 / 6.75; one degree moved the balance about 3 to 4 points between v86 and v87). After that, find out why the rear wing loses load (the air reaching it has energy 0.65) rather than only trimming the front down.

## Flap trim with the deflector (v109): balance does not come back, because the rear wing is being fed wheel wake

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v98 (16 / 51, no deflector) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v107 (deflector, flaps 5 / 6.75) | 1.662 | 0.539 | 1.384 | 0.565 | 1.040 | 53 % | 10.65 % |
| v109 (deflector, flaps 4 / 5.5) | 1.601 | 0.496 | 1.394 | 0.528 | 1.038 | 53 % | 10.84 % |

The first pass read 1.709 at 49 % front (rear wing 0.614); settled, the rear wing fell to 0.528. First-pass readings are not results, again. Trimming the front wing took 0.04 off it and the rear wing lost as much, so the balance stayed at 53 % and the lap gap got worse. Not adopted; flaps stay at 5 / 6.75.

Cause, from the air reaching the rear wing: speed 0.81 of car speed and energy 0.67 with the deflector, against 0.85 and 0.74 on v98. Load goes with speed squared: 0.611 x (0.81 / 0.85)^2 = 0.55, which is the loss. The cross-sections show where it comes from: with the plate, a plume of low-energy air sits above the sidepod at y = 0.6 m, z = 0.7 to 0.9 m from x = 1.4 m back, and reaches the outer half of the rear wing. The plate keeps the upper wheel wake out of the floor (floor-mouth outer energy 0.38 -> 0.51) but leaves it high, on the rear wing's line. Without the plate that wake fell inboard and went into the floor instead.

Next: v110 = plate with its top edge 80 mm lower (Z 577 instead of 657, below the top of the tyre at 635), to see whether the plume comes from the part of the plate standing above the tyre. If the floor keeps its gain and the rear wing recovers, that is the shape; if not, the wake has to be sent outboard (front scoop, endplate fin) rather than held up.

## Deflector with a lower top edge (v110): half the floor gain, rear wing only partly back; lap gap level with the reference

| | Total ClA | Front wing | Floor | Rear wing | CdA | Front | Lap gap |
|---|---|---|---|---|---|---|---|
| v98 (no deflector) | 1.560 | 0.535 | 1.225 | 0.611 | 1.019 | 51 % | 10.63 % |
| v107 (plate top at Z 657) | 1.662 | 0.539 | 1.384 | 0.565 | 1.040 | 53 % | 10.65 % |
| v110 (plate top at Z 577) | 1.608 | 0.535 | 1.310 | 0.559 | 1.006 | 52.5 % | 10.61 % |

Lowering the plate's top edge below the tyre top keeps about half the floor gain (+0.085) and lowers drag by 0.03, and the air reaching the rear wing is cleaner than on any of these runs (speed 0.87, energy 0.80, against 0.85 / 0.74 on v98). The rear wing still makes 0.05 less than on v98, so the onset-energy explanation given for v109 is only part of the story: with a stronger floor the rear wing loses load even in clean air (the two share the same low-pressure region behind the car). The lap gap, 10.61 %, is inside the noise of v98 and v107. Neither plate height is a lap-time gain on its own; the taller plate (v107) stays in car.yaml as the stand-in because it carries more total load, and the anchor stays at v98.

(The run was interrupted at iteration 1225 by a full disk; old case directories from before v90 were deleted, the cut-off step discarded, and the run resumed from 1200.)

## PERRINN F1 reference geometry obtained (private reference, not in the repository)

The user exported the public PERRINN F1 CFD model from Onshape as STEP (one shell, 2577 faces, at 1 : 21.75 scale). Scaled to its 2000 mm width it is a 2017-rules car: 670 mm tyres, wheelbase about 3480 mm, length 5416 mm. It is kept outside the repository (licence terms not confirmed) and used only for comparison. First comparison, cross-sections against AURORA-27 at twelve stations (tools: scratch scripts, picture sent to the user):

- Sidepod: PERRINN's is a wide pod with a deep undercut. At x = 1800 to 2200 its top reaches y = 800 mm at z = 560 while its lower flank is tucked in to y = 650 at z = 250 and meets the floor near y = 600 to 800 only as a thin floor edge; ours is a narrow upright box (y = 360 to 630, z = 110 to 580) standing on the floor. Ours leaves the floor's upper surface outboard of y = 630 open to the air above and gives no overhang to turn air down onto it.
- Rear of the pod: PERRINN's coke bottle tapers to y = 250 to 380 by x = 3000 with the pod top falling to 480; ours is similar in plan but lower.
- Front wing: PERRINN's (2017, 1800 mm span) is not comparable to the 2027 volume.
- Floor: PERRINN's is the 2017 flat floor with a step plane; no guidance for our tunnels.

v104 tried an "undercut" by raising the bottom of our narrow pod and lost floor load; that was not this shape (a wide overhanging top with a tucked flank). Next: check the legal sidepod volume (RV-SIDEPOD) for how wide a 2027 pod may be, then build an overhanging-pod option and run it.

## Research: component force breakdown of a developed open car against ours (PERRINN 2017, luke.cfd)

The one published component breakdown found in the same convention as ours (OpenFOAM, half car at 50 m/s, coefficients times area, doubled to the full car; source https://luke.cfd/2017-perrinn-f1-car/). Downforce positive here.

| Component | PERRINN RANS ClA | PERRINN DDES ClA | AURORA-27 (v98 to v110) | Difference |
|---|---|---|---|---|
| Front wing | 0.79 | 0.82 | 0.54 | -0.25 |
| Floor + diffuser | 1.34 | 1.63 | 1.23 to 1.38 | level (RANS) |
| Rear wing | 0.99 | 0.97 | 0.56 to 0.61 | -0.40 |
| Body + radiator | -0.33 | -0.39 | -0.33 to -0.37 | level |
| Front wheels | -0.01 | -0.08 | -0.19 | -0.18 |
| Rear wheels | -0.01 | -0.06 | -0.24 to -0.26 | -0.24 |
| Total | 2.77 | 2.87 | 1.56 to 1.66 | -1.1 to -1.2 |
| CdA | 1.20 | 1.31 | 1.02 to 1.04 | |

What this changes:

- Our floor is level with this car's and our body lift is normal. The months spent on the floor were on the component that was already closest.
- The deficits are the rear wing (0.40), the front wing (0.25) and the wheels (0.42 of lift against 0.02). The PERRINN wings are 2017 parts (1800 mm front span, a beam wing, a bigger rear wing box), so part of the wing difference is the rule set and not ours to recover.
- The wheel lift is not a rule difference. 0.42 ClA is worth about 1.3 points of lap gap in our model. Isolated-wheel data (Fackrell; TU Delft theses) put a rotating wheel at CL 0.15 to 0.28 on frontal area, which for our tyres is about 0.26 in total, and in the car PERRINN's wheels carry almost none. Known causes of over-read wheel lift in CFD: the contact-patch treatment (a step higher than 0.005 D changes lift by up to 91 %; PERRINN used 10 mm plinths; ours presses the tyre 8 mm into the ground with no plinth, and counts pressure only), and the frozen position of spokes under MRF. tools/wheel_check.py matched isolated-wheel lift within 6 %, so the isolated wheel is right and the in-car value is the open question.
- Rear wing and diffuser: the PERRINN rear wing stalls in isolation and stays attached only with diffuser and beam wing present. 2026/27 has no beam wing (C3.11; only a brace). What 2026 teams use instead: vane arrays on the inner rear brake ducts, diffuser extensions around the crash structure, a large radius on the diffuser's upper-outer corner, the sidewall mousehole with floor louvres ahead of the rear tyre. None of these is on our car.
- 2026 context: about 30 % less downforce and 55 % less drag than 2022-25 cars; floor about 50 % of the total; rear wing efficiency about 3.5 : 1 (ours 0.59 / 0.083 = 7, suspiciously good for a wing said to be underperforming: it is lightly loaded).

Not found: any component breakdown for a 2022-26 car; numbers for diffuser angle or exhaust effects; real-car upper-body lift. Four of the allowed sites refused the automated reader and were left alone.

Next, in this order: (1) on v111's result, map where on the tyres the lift comes from (contact-patch wedge, top, or sidewall) and compare with the isolated wheel; (2) rear wing loading (it is at the legal-volume limit in size but far below a loaded wing's efficiency ratio, so camber and incidence are the levers, with the rear brake-duct vanes); (3) front wing.

## Where the tyre lift comes from (v111 first pass, tools/wheel_lift_map.py)

Question from the PERRINN comparison: our wheels lift 0.42 to 0.46 ClA where the published PERRINN figure is 0.02. Is that the contact-patch treatment?

Method: pressure on the frontWheel and rearWheel patches, split by angle round the axle and by surface (results/wheel_lift_v111_pod_overhang.json).

| Zone | Front wheels | Rear wheels |
|---|---|---|
| Contact patch, +-15 deg | +0.010 | +0.015 |
| Lower wedges either side of it | +0.029 | +0.036 |
| Leading and trailing faces | -0.001 | +0.007 |
| Top of the tread, 135 to 225 deg | -0.232 | -0.339 |
| Sidewalls | -0.004 | -0.002 |
| Total | -0.194 | -0.281 |

Findings:
- It is not the contact patch. The ground contact region adds a little downforce. The 8 mm sink is not the cause, and a plinth back-to-back would not move this number.
- All of the lift is suction over the top of the tread: centreline pressure coefficient -1.0 (front) and -1.2 (rear) at the crown, flow attached until 35 to 45 degrees behind the crown.
- The front pair in the car (-0.194) lifts the same as the front pair alone in clean air (-0.195, cfd_wheel_45_r45). The car's bodywork is doing nothing to the flow over the front tyres.
- Tunnel measurements of a rotating wheel (Fackrell) put separation slightly ahead of the crown, with weaker suction on top and a pressure peak above 1 in front of the contact patch. Our peak in front of the patch is 1.03 and our separation is late. So our isolated-wheel total matches the tunnel figure (0.415 against 0.44) with a different distribution: too much from the top, nothing from the patch. The total was matched by tuning the shoulder radius (45 mm), which is a calibration of one number, not a validation of the flow.
- The mesh has no wall layers on the tyres (snappy addLayers false, wall functions, 12 to 25 mm surface cells). Late separation on a wall that moves against the stream is the expected error of that set-up.

What this means: the wheel lift may be over-read on the car, where what matters is how the tyre top interacts with the flow that the front wing and bodywork send over it, but the contact patch is ruled out. Open check: a wall-layer mesh on the isolated wheel, compared with the tunnel pressure trace round the centreline, before any wheel bodywork is judged with this model.

Also recorded here: the front wing alone, at the steepest legal flaps, makes 1.45 (w3); on the car it is trimmed to 0.54 to hold the balance near 50 % front. So the front wing's deficit against PERRINN is a choice forced by the rear, not a limit of the wing. The car is rear-limited: every 0.1 found at the rear (wing or rear floor) can be matched with front flap. The rear wing alone makes 0.81 (w1) and 0.56 to 0.62 on the car.

## v111: sidepod with an overhanging top and an undercut flank (PERRINN-style section). Not adopted

Change: sidepod widened at the top (half-width up to 172 mm, moved outboard) with the lower flank tucked in by up to 170 mm (new option body.pod_tuck). Legal (inside RV-SIDEPOD and RV-EC). 16/51, deflector as on v107.

| Run | Total | Front wing | Floor | Rear wing | Body | CdA | Front | Gap |
|---|---|---|---|---|---|---|---|---|
| v107 (same car, box sidepod) | 1.662 | 0.539 | 1.384 | 0.565 | -0.33 | 1.040 | 53 % | 10.65 |
| v111 first pass (650) | 1.694 | 0.544 | 1.321 | 0.618 | -0.288 | | 51 % | 10.65 |
| v111 settled (650-1250) | 1.600 | 0.538 | 1.317 | 0.536 | -0.291 | 1.060 | 56 % | 11.17 |

- Body lift fell by 0.04, as the undercut was meant to do. The floor and rear wing readings are lower, drag is 2 % higher, and the balance moved forward. Net: worse on lap time; not adopted. The pod_tuck option stays in the code.
- Rear wing onset: speed 0.81, energy 0.66 (v98: 0.85 / 0.74). The wider pod top does not clean up the rear wing's feed.
- Method warning: the totals wander slowly. v111's average over iterations 1000-1250 is 1.66 while its 650-1250 average is 1.60; v107's are 1.60 and 1.66, the other way round. So these two cars cannot be told apart on total downforce, and differences below about 0.07 between single runs are not findings even after the extension. The component shifts that repeat across runs (body lift, floor after the deflector) are what to trust.

## Rear wing: what the legal box allows

- RV-RW-PROFILES is 465 mm long and 135 mm tall at the centre (95 mm at the tip). Our two elements fill its height: the flap trailing edge is at Z = 878 to 880 against the 880 limit. More camber on either element, or more main-plane incidence, leaves the box (9 combinations checked, all illegal).
- Not used so far, both allowed by C3.11.1: a Gurney of up to 10 mm on the upper trailing edge of the rearmost section, and a third element. The Gurney must itself be inside the box, so it trades against flap angle: flap 22 deg with 10 mm, or 24.5 deg with 6 mm, are legal. New option wings.rear.gurney. Runs w4 and w5 test both on the wing alone (0.811 without, w1).

## Rear wing alone: Gurney and three elements (w4, w5, w6)

| Run | Wing | ClA alone | CdA |
|---|---|---|---|
| w1 | two elements, flap 27.5 deg (as on the car) | 0.811 | 0.148 |
| w4 | flap 22 deg + 10 mm Gurney | 0.818 | 0.156 |
| w5 | flap 24.5 deg + 6 mm Gurney | 0.841 | 0.161 |
| w6 | three elements (180/115/85 mm) | 0.695 | |

The wing is at the limit of its legal box: +4 % at best, for 9 % more drag. Three elements are worse. The rear wing's deficit on the car (0.56 to 0.62 against 0.81 alone) is the air it is fed, not its shape.

## Where the rear wing's tired air comes from (v112 first-pass field, tools/trace_back.py, tools/wake_birth.py)

Method: 60 streamlines followed backwards from a grid just ahead of the rear wing (x = 3.50, y 0.03 to 0.53, z 0.755 to 0.875) to ahead of the car, recording where each first drops below 0.9 and 0.7 of free-stream energy.

- Outer 30 % of the span (y > 0.40): energy 0.75 to 1.0. Inner 60 % (y < 0.35): 0.2 to 0.5 in the lower half of the box, 0.4 to 0.7 in the upper half.
- All 60 lines start ahead of the car at y 0 to 0.4, z 0.3 to 0.65: air that passes over the nose and chassis top. None comes from the front wheels. The front-wheel wake is not what starves the rear wing (correcting the v109 note).
- Where the loss starts: 15 lines at x 0.8 to 1.3 (cockpit opening front, y 0.1 to 0.3, z 0.6 to 0.7), 20 at x 1.3 to 2.0 (helmet, halo, roll hoop; z 0.74 to 0.87), 21 at x 2.0 to 3.0 (airbox pod top on the centreline, z 0.95).
- Side view at y = 0.3: a dead region above the engine deck from x 1.3 to 3.0, z 0.5 to 0.9. Cross-sections: air outboard of the halo is still healthy at x = 1.6 and at 0.4 to 0.6 by x = 1.8; by 2.4 the whole space y 0.1 to 0.5, z 0.55 to 0.9 is below 0.3. The cockpit's dead air spills round both sides of the roll hoop block and separates over the deck.

Audit finding: the cockpit opening is a bare 950 x 470 mm tub with the helmet as a sphere in it. C12.6.1 requires two areas of side padding (at least 95 mm thick, XC - 400 to XC - 75, above Z = 545, at least as high as the survival cell and as high as practicable, joined to the rear padding). They were not drawn. Added as option body.side_padding [top Z at the front, at the helmet centre, at the rear]; v113 tests [650, 715, 765].

Still open after that: the cockpit ahead of the helmet (driver's shoulders and arms fill part of it on a real car; a legal screen lip on the front rim), the roll hoop block's blunt sides (260 mm wide, slab-sided), and no engine air drawn into the airbox inlet (solid in our model; on a real car it swallows part of the helmet wake).

## v112: 6 mm rear wing Gurney on the full car. Not adopted

| Run | Total | Floor | Rear wing | Rear wing CdA | CdA | Front | Gap |
|---|---|---|---|---|---|---|---|
| v107 (no Gurney, flap 27.5) | 1.662 | 1.384 | 0.565 | 0.086 | 1.040 | 53 % | 10.65 |
| v112 first pass | 1.758 | 1.399 | 0.653 | | | 50 % | 10.25 |
| v112 settled | 1.655 | 1.374 | 0.565 | 0.093 | 1.051 | 54 % | 10.81 |

The 4 % found on the wing alone does not survive on the car: same rear wing load, 8 % more rear wing drag. Not adopted; the option stays. Useful by-product: every other component repeats v107 within 0.01, so on an unchanged car the 650-1250 average is repeatable to about 0.01 and the 0.07 wander seen on v111 belongs to that geometry.

## v113: the mandatory side head padding. Drawn and kept

Rule C12.6.1 requires padding at least 95 mm thick each side of the helmet. We had never drawn it: the helmet sat in a bare 470 mm wide tub.

| Run | Total | Floor | Rear wing | Body | CdA | Front | Gap |
|---|---|---|---|---|---|---|---|
| v107 (no padding) | 1.662 | 1.384 | 0.565 | -0.331 | 1.040 | 53 % | 10.65 |
| v113 first pass | 1.780 | 1.423 | 0.668 | -0.367 | 1.073 | 50 % | 10.04 |
| v113 settled | 1.680 | 1.429 | 0.545 | -0.354 | 1.014 | 54 % | 10.56 |

Settled: drag down 0.026 (the tub no longer scoops air), floor up 0.045, rear wing down 0.020, body lift 0.023 worse. Net 0.09 points, which is at the edge of what one run can show. Energy reaching the rear wing is unchanged (0.71). It is a mandatory part, so it stays in the car; the anchor is not moved on one run. Fifth run in a row where the first pass read about 0.1 higher than the settled value.

The trace-back on this field still puts the largest share of tired air at the cockpit, halo and airbox (17 of 60 lines, energy 0.49 at the wing) and the engine cover top (13 lines). Next: longer, fin-like airbox pod tail (v114).

## v114: longer, fin-like airbox pod tail. Not adopted

| Run | Total | Floor | Rear wing | Body | CdA | Gap | Rear wing onset: speed / energy / angle |
|---|---|---|---|---|---|---|---|
| v113 (padding) | 1.680 | 1.429 | 0.545 | -0.354 | 1.014 | 10.56 | 0.81 / 0.71 / -8.8 deg |
| v114 first pass | 1.752 | 1.414 | 0.652 | -0.368 | 1.067 | 10.11 | 0.78 / 0.67 / -9.0 deg |
| v114 settled | 1.656 | 1.417 | 0.529 | -0.348 | 1.011 | 10.64 | 0.85 / 0.78 / -10.3 deg |

The fin did what it was drawn for: air reaching the rear wing is faster (0.85 from 0.81) and has more energy (0.78 from 0.71, the best we have recorded). The wing still made less (0.529 from 0.545), because the air also arrives pointing 1.5 degrees further downwards, which takes angle of attack off a wing that is already at the steepest shape the legal box allows. Lesson: energy at the wing is not the whole story; the downward angle of the air coming off the engine cover (8 to 10 degrees) costs the wing as much as the tired air does. Not adopted; option kept. Next cockpit step (v115): scuttle, steering wheel and arms in the opening; then look at the engine cover's downward slope ahead of the wing.

## v115: what actually sits in the cockpit opening. Kept, confirmation run queued

Our cockpit cut ran 950 mm forward of the cockpit datum as an open pit above the driver's legs, with only a helmet in it. A real car has the chassis top closed ahead of the opening, a steering wheel, and the driver's arms and shoulders. v115 draws those (front edge of the opening 850 mm ahead of XC, the pre-2026 template length; the 2027 template is an FIA CAD file we do not have).

| Run | Total | Floor | Rear wing | Body | CdA | Front | Gap | Rear wing onset: speed / energy / angle |
|---|---|---|---|---|---|---|---|---|
| v113 (padding) | 1.680 | 1.429 | 0.545 | -0.354 | 1.014 | 54 % | 10.56 | 0.81 / 0.71 / -8.8 deg |
| v115 first pass | 1.847 | 1.444 | 0.718 | -0.373 | 1.061 | 48 % | 9.65 | 0.90 / 0.84 / -11.8 deg |
| v115 settled | 1.737 | 1.423 | 0.625 | -0.361 | 1.025 | 51 % | 10.12 | 0.90 / 0.86 / -10.2 deg |

Rear wing +0.080 settled, five times the run-to-run repeat, with the air reaching it at energy 0.86 (0.71 before). Front share back to 51 %. This confirms the trace-back diagnosis: the open cockpit was the main source of the tired air at the rear wing. The parts are in car.yaml. The anchor moves only after v116 (same car, front ride height 17 mm) repeats it.

## v116: confirmation of the filled cockpit. Anchor moved, benchmark 10.12 %

| Run | Ride height | Total | Floor | Rear wing | CdA | Front | Gap |
|---|---|---|---|---|---|---|---|
| v115 settled | 16 / 51 | 1.737 | 1.423 | 0.625 | 1.025 | 51 % | 10.12 |
| v116 first pass | 17 / 51 | 1.841 | 1.457 | 0.710 | 1.068 | 47 % | 9.73 |
| v116 settled | 17 / 51 | 1.735 | 1.417 | 0.638 | 1.025 | 50 % | 10.07 |

Repeats within 0.002 on the total. `aero_anchor` is now v115_cockpit_fit; the benchmark reads 10.12 % (was 10.63 %). The Straight Mode anchor (v85) is still the older car without these parts and needs a re-run.

Correction to the v114 note: the downward angle of the air ahead of the rear wing (-10 to -12 deg) rises with the wing's own load (a downforce wing pulls the air ahead of it downwards), so it is partly an effect of the wing working, not only a loss imposed by the engine cover.

## v117: Straight Mode on the current car. Straight-line anchor moved, benchmark 10.22 %

| Run | Car | Total | Floor | Rear wing | CdA |
|---|---|---|---|---|---|
| v85 (old anchor) | 15 / 51, before deflector, padding, cockpit | 1.104 | 1.117 | 0.286 | 0.877 |
| v117 settled | current car, 16 / 51 | 1.301 | 1.387 | 0.263 | 0.899 |

Both anchors now describe the same car. Drag on the straights is 0.022 higher than the benchmark had assumed, so the gap reads 10.22 % (10.12 % with the stale straight-line anchor). Flattening the wings takes only 12 % off the drag (1.025 to 0.899): the wings carry 0.08 of the drag, the wheels 0.44 and the body 0.30.

Tyre lift, closed: the isolated wheel check already on file (wheel_45_r45) gives a lift coefficient of 0.415 against 0.44 in the tunnel reference, so the wheel lift in the car runs is in line with measurement.

## v118: roll hoop and airbox pod tapered in plan. Not adopted

| Run | Total | Floor | Rear wing | CdA | Front | Rear wing onset: speed / energy |
|---|---|---|---|---|---|---|
| v115 (current car) | 1.737 | 1.423 | 0.625 | 1.025 | 51 % | 0.90 / 0.86 |
| v118 first pass | 1.820 | 1.444 | 0.699 | 1.071 | 49 % | 0.86 / 0.78 |
| v118 settled | 1.702 | 1.421 | 0.592 | 1.020 | 52 % | 0.86 / 0.78 |

Narrowing the block behind the head from 260 to 190 mm loses 0.033 at the rear wing; the air reaching the wing is slower and more tired, not less. With v114 (fin tail, also a loss) this closes reshaping the airbox for now: the wide, short pod is the better of the shapes tried. Not adopted; option kept.

## v119: fairing tails on the halo. Rejected on the first pass

90 mm tails behind the halo's centre pillar and front arcs (C3.13.3 allows a fairing inside RV-HALO). First pass 1.752 total, rear wing 0.623, against 1.847 / 0.718 for the current car at the same stage (v115); the first-pass to settled offset has been 0.10 to 0.12 on the last six runs, so this is a loss of about 0.09 and was not settled. The tails as drawn also reach into the cockpit entry space above the opening, which C12.2.1 keeps clear, so the shape would not be legal anyway. Option kept, off.

Next (v120): a 10 mm upright lip on the diffuser roof's trailing edge, with the roof's exit lowered 10 mm so the lip stays under the 250 mm limit. Aim: load at the back of the floor, which is where the car needs it for balance (the floor's load is concentrated in its front third: strips 3 and 4 of 16 carry 0.48 of 1.41).

## v120: 10 mm lip on the diffuser trailing edge. Rejected on the first pass

The diffuser roof is already at the 250 mm limit at its exit, so a lip can only be had by lowering the roof by the lip's height (exit 240 -> 230, lip to 249).

| First pass (650) | Total ClA | Floor | Rear wing | CdA |
|---|---|---|---|---|
| v115 (current car) | 1.847 | 1.444 | 0.718 | 1.061 |
| v120 (roof -10 mm, 10 mm lip) | 1.832 | 1.419 | 0.722 | 1.072 |

The lip does not pay for the 10 mm of diffuser exit height it costs: floor -0.025, drag +0.011, rear wing unchanged. The last two floor strips rise only from 0.024 to 0.030. Not settled, not adopted. The option `floor.diffuser_gurney` stays in the code.

Next, v121: the opening in the diffuser side wall ("mousehole") that three of the four top 2026 cars carry. The option `floor.sidewall_hole` exists but has no recorded run on this car.

## v121: opening in the diffuser side wall. Neutral on the first pass, not adopted

`floor.sidewall_hole: [-200, 0, 40, 120]` (x from the rear axle, z).

| First pass (650) | Total ClA | Floor | Rear wing | CdA |
|---|---|---|---|---|
| v115 (current car) | 1.847 | 1.444 | 0.718 | 1.061 |
| v121 (side wall opening) | 1.849 | 1.439 | 0.726 | 1.070 |

No change in load, drag +0.009. Not settled. On the real cars the opening works with louvres in the floor corner and the Rear Drum Deflector beside it; alone it does nothing here.

Next, v122: a stand-in Rear Drum Deflector (C3.14.5, optional; legal volume RV-RWH-FDEF is an FIA CAD file and not public). Plate just inboard of the rear tyre, below the axle, x -300..200 and z -300..-40 from the wheel centre: `wheels.rear_rear_deflector: [-300, 200, -300, -40, 25, 8]`. The same kind of plate at the front was the largest single gain of the last twenty runs.

## v122: stand-in Rear Drum Deflector below the axle. Rejected on the first pass

| First pass (650) | Total ClA | Floor | Rear wing | Rear wheels | CdA |
|---|---|---|---|---|---|
| v115 (current car) | 1.847 | 1.444 | 0.718 | -0.271 | 1.061 |
| v122 (plate x -300..200, z -300..-40) | 1.596 | 1.259 | 0.695 | -0.320 | 1.058 |

A clear loss: floor -0.185, and the loss starts at mid-floor (strip 8 onwards), so the plate is choking the channel between the diffuser wall and the tyre rather than shielding it. Same pattern as the front plate that reached the ground (v106). Not settled.

Next, v123: the same plate above the axle only (z 40..330), the arrangement that worked at the front (v107).

## v123: stand-in Rear Drum Deflector above the axle only. Neutral on the first pass, not adopted

| First pass (650) | Total ClA | Floor | Rear wing | Rear wheels | CdA |
|---|---|---|---|---|---|
| v115 (current car) | 1.847 | 1.444 | 0.718 | -0.271 | 1.061 |
| v123 (plate x -300..200, z 40..330) | 1.853 | 1.445 | 0.710 | -0.257 | 1.083 |

No load change, drag +0.022. Not settled. With v120 to v122 this closes add-on parts at the rear for now.

Correction to what was said about the rear wing's shape: the wing already fills RV-RW-PROFILES (135 mm tall at the centre, 95 at the tip; see "Rear wing: what the legal box allows"), so a deeper centre section is not available. Its deficit is the air it is fed.

Next, v124: the opposite of v118. v118 narrowed the block behind the head and lost; the side view at y = 0.3 shows dead air above the deck from x 1.3 to 3.0, z 0.5 to 0.9, behind the cockpit side padding. v124 fills that space with body: the deck's front raised and widened into shoulders behind the padding (`body.deck: [[20, 250, 420, 760], [300, 215, 380, 720], [700, 150, 300, 600], [-500, 100, 230, 480], [-60, 55, 220, 380]]`; default is 165 wide and 640 high at the front), tapering to the unchanged tail.

## v124: deck shoulders behind the cockpit. Neutral on the first pass, not adopted

| First pass (650) | Total ClA | Floor | Rear wing | CdA | Rear wing onset: speed / energy |
|---|---|---|---|---|---|
| v115 (current car) | 1.847 | 1.444 | 0.718 | 1.061 | |
| v124 (shoulders) | 1.844 | 1.440 | 0.733 | 1.069 | 0.88 / 0.79 |

The rear wing gains 0.015 (its best first-pass reading so far) and the body's lift grows by about the same, so the total does not move; drag +0.008. Not settled, not adopted; option `body.deck` kept.

Seven single-part changes since v115 have given nothing (v118 to v124). Stepping back: the floor carries 0.48 of its 1.42 in two strips near the front throat and about 0.06 per strip over its rear half, so the floor's centre of pressure is far forward and it is the rear of the car that is short of load. The attitude (16 / 51) was last swept at the rear on the v88 / v89 car (50 against 51: flat), before the deflector, padding and cockpit changes. v125 runs the current car at 16 / 45 to see whether less rake moves floor load rearwards.

## v125: current car at 16 / 45 (rear 6 mm lower). Gain; next step and confirmation queued

| Run | Total ClA | Floor | Rear wing | Front wheels | CdA | Front |
|---|---|---|---|---|---|---|
| v115 (16 / 51), settled | 1.737 | 1.423 | 0.625 | -0.196 | 1.025 | 51 % |
| v125 first pass | 1.899 | 1.443 | 0.746 | -0.171 | 1.079 | |
| v125 (16 / 45), settled | 1.766 | 1.420 | 0.649 | -0.177 | 1.026 | 51 % |

+0.029 at the same drag: rear wing +0.024, front wheels +0.019 less lift. The floor total is unchanged but it moves rearwards as hoped: the first four strips lose 0.074 and strips 5 to 16 gain 0.071 (the last six go from 0.235 to 0.317). The balance does not change because the rear wing's gain is matched by the front wheels'.

The gain is above the 0.01 repeat but below the 0.07 single-run caution, so it is not adopted yet. v126 runs 16 / 40 to see whether the trend continues; the better of the two is then confirmed 1 mm away before the anchor moves.

## v126: 16 / 40. Worse on the first pass; the rear optimum is near 45

| First pass (650) | Total ClA | Floor | Rear wing | Body | CdA |
|---|---|---|---|---|---|
| v115 (16 / 51) | 1.847 | 1.444 | 0.718 | | 1.061 |
| v125 (16 / 45) | 1.899 | 1.443 | 0.746 | -0.366 | 1.079 |
| v126 (16 / 40) | 1.765 | 1.438 | 0.692 | -0.397 | 1.037 |

Five millimetres further down loses 0.13: the rear wing drops below its 51 mm value and the body lifts more. Not settled. v127 runs 16 / 44 as the confirmation of v125.

## v127: confirmation at 16 / 44. Rear height 45 adopted, benchmark 10.12 %

| Settled | Total ClA | Floor | Rear wing | Front wheels | CdA | Front |
|---|---|---|---|---|---|---|
| v115 (16 / 51) | 1.737 | 1.423 | 0.625 | -0.196 | 1.025 | 51 % |
| v125 (16 / 45) | 1.766 | 1.420 | 0.649 | -0.177 | 1.026 | 51 % |
| v127 (16 / 44) | 1.762 | 1.434 | 0.623 | -0.178 | 1.022 | 52 % |

Two runs 1 mm apart agree on the total (+0.025 and +0.029) at unchanged drag, so the anchor moves to v125. The split differs between them: v125 has it at the rear wing, v127 at the floor; the front-wheel gain (0.018) is in both. v127's first pass (1.848) sat well below v125's (1.899), so the first-pass ordering rule failed here by 0.05: first-pass differences below about 0.05 should not be used to reject. v120, v121, v123 and v124 were rejected on first-pass differences smaller than that and remain open, not closed.

The Straight Mode anchor (v117) is still at 16 / 51.

## v128: Straight Mode at 16 / 45 (settled, 1250 iterations)

| | Total | Floor | Rear wing | Front wheels | Drag |
|---|---|---|---|---|---|
| v117 (16 / 51) | 1.301 | 1.387 | 0.263 | -0.198 | 0.899 |
| v128 (16 / 45) | 1.283 | 1.363 | 0.258 | -0.182 | 0.887 |

Both differences (-0.018 downforce, -0.012 drag) are close to the repeat of single settled runs. Adopted as the Straight Mode anchor
not as a gain but so both modes are read at the same ride height. Benchmark 10.08 % (was 10.12 %). 24 tests pass.

## v129 / v130: cockpit shoulders (body.deck) at 16 / 45 and 16 / 44

| Settled | Total | Floor | Rear wing | Front wheels | Drag |
|---|---|---|---|---|---|
| v125 (16 / 45, no shoulders) | 1.766 | 1.420 | 0.649 | -0.177 | 1.026 |
| v129 (16 / 45, shoulders) | 1.808 | 1.425 | 0.678 | -0.177 | 1.030 |

| v127 (16 / 44, no shoulders) | 1.762 | 1.434 | 0.623 | -0.178 | 1.022 |
| v130 (16 / 44, shoulders) | 1.786 | 1.460 | 0.617 | -0.176 | 1.027 |

Two pairs 1 mm apart agree in sign: +0.042 and +0.024 total, drag +0.004 and +0.005. Adopted (body.deck in car.yaml, anchor v129).
Where the gain sits does not repeat: rear wing in the first pair (+0.029), floor in the second (+0.026). Benchmark 9.84 % (was 10.08 %),
but that reads v129 alone, the more favourable of the two; on the pair average (+0.033) the gain is about 0.1 %, so roughly 9.95 % is the
fairer figure. The Straight Mode anchor (v128) is still the car without shoulders. 24 tests pass.
Next: v131, lower engine cover widened to cover the cam covers and exhaust (tools/packaging_check.py: 390 cm3 outside -> 0).

## v131: lower engine cover widened to cover the engine (settled)

| Settled (16 / 45) | Total | Floor | Rear wing | Drag | Front |
|---|---|---|---|---|---|
| v129 | 1.808 | 1.425 | 0.678 | 1.030 | 50 % |
| v131 (cover +35 mm per side over the rear of the engine) | 1.815 | 1.437 | 0.669 | 1.036 | 51 % |

Both differences (+0.007 downforce, +0.006 drag) are inside the repeat of a settled run: neutral. Adopted as a packaging fix, not a
gain: heads, cam covers, exhaust manifolds and plenum are now inside the bodywork (was 390 cm3 outside per side), guarded by
test_engine_inside_bodywork. Benchmark 9.91 % (the drag reading moves it from 9.84 %). 25 tests pass.
Open: 8 cm3 of the sump's rear corner below the floor's top surface; Straight Mode reference (v128) predates shoulders and cover, v132 reruns it.

## v132: Straight Mode on the current car (settled)

| | Total | Floor | Rear wing | Drag |
|---|---|---|---|---|
| v128 (no shoulders, old cover) | 1.283 | 1.363 | 0.258 | 0.887 |
| v132 (v131 car, wings flattened) | 1.297 | 1.370 | 0.263 | 0.898 |

+0.014 downforce and +0.011 drag, both near the repeat. Adopted as the Straight Mode anchor so both modes are the same car.
Benchmark 9.94 % (9.91 % with the old straight anchor). 25 tests pass. The sump's rear corner is relieved over the rising floor:
packaging check 0.1 cm3 outside across the power unit. Next: v133, diffuser side-wall opening at 16 / 45.

## v133: diffuser side-wall opening at 16 / 45 (settled): no effect

| Settled | Total | Floor | Rear wing | Rear wheels | Drag |
|---|---|---|---|---|---|
| v131 | 1.815 | 1.437 | 0.669 | -0.277 | 1.036 |
| v133 (opening x XR-200..XR, z 40..120) | 1.822 | 1.437 | 0.671 | -0.275 | 1.032 |

+0.007 and -0.004: inside the repeat on every component. Closed as no effect at this size and position; not adopted.
Next: v134, plate above the rear axle inboard of the wheel (v123 reopened).

## v134: plate above the rear axle at 16 / 45 (settled): not adopted

| Settled | Total | Floor | Rear wing | Rear wheels | Drag |
|---|---|---|---|---|---|
| v131 | 1.815 | 1.437 | 0.669 | -0.277 | 1.036 |
| v134 | 1.824 | 1.441 | 0.660 | -0.265 | 1.056 |

Rear-wheel lift falls by 0.012 as intended, the rear wing gives 0.009 back, and drag rises 0.020 (worth +0.14 % of lap time against
-0.03 % from the downforce). Closed. v133 and v134 together: the two ideas reopened after first-pass rejections both settle as nothing.

Scale reminder from the benchmark table: the 2026 pole car is 5.35 ClA in the lap model, ours 1.82. Add-ons worth 0.01 do not
matter. The car is rear-limited (front wing trimmed to 0.54 of a possible 1.45), and the wheels lift 0.45 where the PERRINN figure is 0.02.
Next: the open check from the wheel-lift map, four wall layers on the isolated front wheels (wheel_45_r45_L4 against wheel_45_r45),
new switch cfd.LAYERS.

## Wall layers on the isolated front wheels (wheel_45_r45_L4): the tyre lift is not a mesh artefact

| Two front wheels alone, 50 m/s | Cells | Lift coefficient | Drag coefficient |
|---|---|---|---|
| No wall layers (as every car run) | 1.03 M | 0.415 | 0.480 |
| Four wall layers on the tyres | 1.08 M | 0.439 | 0.557 |
| Wind tunnel, isolated rotating wheel (Fackrell, values from memory) | | 0.44 | 0.58 |

With layers both numbers move towards the tunnel figure; lift goes up slightly, not down. So the suspicion from the wheel-lift map
(late separation without wall layers inflating the suction over the tread) is withdrawn for the isolated wheel: about 0.2 of lift per
pair is what an exposed rotating wheel does. The near-zero wheel lift in the PERRINN table is then a property of that car in its flow
(or of how its wheel forces were counted), not something a mesh change will give us. What remains true: drag on the wheels is
under-read by about 14 % without layers (0.226 against 0.262 CdA for the front pair), so the car's drag is probably a little optimistic.
Not changed in the car runs: layers on the whole car would move every baseline, for a correction of about +0.07 CdA on four wheels.

## v135: diffuser roof starting 200 mm later (settled): no effect

| Settled | Total | Floor | Floor load on front axle | Rear wing | Drag | Front |
|---|---|---|---|---|---|---|
| v131 | 1.815 | 1.437 | 0.676 | 0.669 | 1.036 | 50.7 % |
| v135 (rise from XR-1000) | 1.799 | 1.428 | 0.666 | 0.668 | 1.036 | 50.5 % |

-0.016 total, inside the repeat, and the balance does not move: the intended rearward shift of floor load is 0.2 points. The first-pass
balance of 47.6 % was a first-pass artefact. Not adopted. v136 runs the opposite (rise from XR-1400) to see whether the floor responds to
this at all.

## v136: diffuser roof starting 200 mm earlier (settled): no effect. Diffuser start closed in both directions

| Settled | Total | Floor | Rear wing | Drag | Front |
|---|---|---|---|---|---|
| v131 | 1.815 | 1.437 | 0.669 | 1.036 | 50.7 % |
| v135 (rise from XR-1000) | 1.799 | 1.428 | 0.668 | 1.036 | 50.5 % |
| v136 (rise from XR-1400) | 1.796 | 1.419 | 0.674 | 1.036 | 50.8 % |

Both directions sit 0.016 to 0.019 below v131 with identical drag and balance: the floor does not respond to where the roof starts to rise.
Underfloor load per strip, front to rear (v131): 0.04, 0.04, 0.22, 0.25, 0.19, 0.14, 0.11, 0.10, 0.09, 0.08, 0.06, 0.05, 0.07, 0.05, 0.05, 0.02.
The suction peaks just behind the mouth and decays all the way back; with 16 mm front and 45 mm rear ride height the ground gap itself
opens rearwards, so the whole floor already acts as one diffuser and the roof shape at the back adds little. 16 / 40 lost 0.13 on its first pass (v126).
Next: v137, the rear half of the engine deck kept higher, aimed at the 9 to 10 degree downward angle of the air reaching the rear wing.

## v137: engine-deck tail 40 to 60 mm higher (settled): small gain at the rear wing, inside the repeat band

Aim: air reaches the rear wing pointing 9 to 10 degrees down; a shallower deck behind the shoulders should reduce that.

| Settled, 16 / 45 | Total | Floor | Rear wing | CdA | Front |
|---|---|---|---|---|---|
| v131 (anchor) | 1.815 | 1.437 | 0.669 | 1.036 | 50.7 % |
| v137 (deck tail high) | 1.833 | 1.442 | 0.692 | 1.036 | 49.4 % |

The change is in the intended place (rear wing +0.023, nothing else moves, drag identical) but +0.018 total is inside the
0.01 to 0.02 repeat band. Not adopted on this run alone. v138 takes a larger step in the same direction (tail a further
40 to 50 mm up) to see whether the rear wing responds in proportion; if it does, the better of the two gets a 16 / 44
confirmation.

## v138: engine-deck tail a further 40 to 50 mm up (settled): no further gain. Deck height closed as a small lever

| Settled, 16 / 45 | Total | Floor | Rear wing | CdA | Front |
|---|---|---|---|---|---|
| v131 (anchor) | 1.815 | 1.437 | 0.669 | 1.036 | 50.7 % |
| v137 (tail +40 to 60) | 1.833 | 1.442 | 0.692 | 1.036 | 49.4 % |
| v138 (tail +80 to 110) | 1.821 | 1.444 | 0.685 | 1.025 | 49.4 % |

Both raised decks give the rear wing about +0.02 and the second step adds nothing, so the effect is real but saturated at
roughly 0.02 (0.06 % of lap time). Not worth a confirmation run on its own; the v137 deck is kept as an option to fold
into the next adopted change.

## Where the floor's load sits (v131), and v139: throat moved aft

The car is rear-limited: the front wing is trimmed to 0.54 of a possible 1.45 to hold the balance. Split of v131 by axle:
floor 1.437 = 0.676 front + 0.761 rear (47 % front); rear wing 0.762 rear; rear wheels -0.251 rear. The floor's suction
peaks in strips 3 to 5 of 16, directly behind the mouth, because the underside is flat at Z = 0 from XF + 1150 and the
rake opens the gap from there rearwards: the smallest gap is at the front of the throat. The outer underside makes
nothing at all over the last third of the floor.

v139 tilts the throat so the smallest gap sits at XF + 2000 (tunnel_front [[900, 45], [1150, 25], [2000, 0]]: gap 46 mm
at 1150 falling to 33 mm at 2000, against 26 mm rising to 33 mm today). Expectation: the suction peak moves about 800 mm
aft. The floor total may fall; what matters is the rear-axle share, since every 0.1 moved to the rear can be matched by
front flap that is currently unused. Judged on rear-axle floor load and balance, then re-trimmed with front flap.

## v139: floor throat moved 800 mm aft (settled): the front of the floor loses 0.08, the rear gains nothing. Not adopted

| Settled, 16 / 45 | Total | Floor | Floor on front axle | Floor on rear axle | Rear wing | CdA | Front |
|---|---|---|---|---|---|---|---|
| v131 (anchor) | 1.815 | 1.437 | 0.676 | 0.761 | 0.669 | 1.036 | 50.7 % |
| v139 (throat aft) | 1.743 | 1.364 | 0.599 | 0.765 | 0.674 | 1.027 | 47.9 % |

The balance moves rearwards only because the front of the floor gives up load; the rear-axle floor load is unchanged
to 0.004. Re-trimming with front flap would at best return to v131's total. Not adopted.

Pattern across v133, v135, v136 and v139: the floor's rear-axle load (0.76) has not moved for a side-wall opening, a
later or earlier diffuser start, or a different throat. It is set by something none of these touch, most likely the
pressure the diffuser exhausts into behind the car and between the rear tyres. That, not the floor's own shape, is the
next thing to measure (base pressure at the diffuser exit plane against the isolated-floor tests).

The machine restarted twice during this run (once in the first pass, once at step 975 of the extension); the extension
was resumed from the intact step 975, and the 650 to 1250 average is over the full window.

v140: the v137 deck at 16 / 44 as the confirmation pair for its +0.02 at the rear wing (compare v130: 1.786, rear wing 0.617).

## v140: the v137 deck at 16 / 44 (settled): not confirmed. Higher deck tail closed

| Settled, 16 / 44 | Total | Floor | Rear wing | CdA | Front |
|---|---|---|---|---|---|
| v130 (shoulders) | 1.786 | 1.460 | 0.617 | 1.027 | 52.2 % |
| v140 (shoulders + deck tail high) | 1.757 | 1.442 | 0.612 | 1.025 | 52.1 % |

The +0.02 at the rear wing seen at 16 / 45 (v137, v138) does not repeat 1 mm lower. Not adopted; the anchor stays v131.

## Flow down the floor and diffuser (v140 field, tools/diffuser_stations.py, tools/field_stations.py)

Question from v139: what sets the floor's rear-axle load, which four floor changes have not moved?

- Static pressure in the diffuser channel (y 0.15 to 0.49) is only -0.2 to -0.35 from the diffuser start (x = 2.2) to the exit
  (x = 3.7), and -0.23 at the exit plane itself. Behind the rear tyre the air is half reversed at -0.22. So the diffuser
  exhausts into about -0.2 and adds almost no suction of its own: it is not pumping.
- Under the floor the pressure coefficient reaches -1.1 to -1.4 at the front of the throat (x = 1.2), is back to -0.7 by 1.5,
  -0.4 by 1.9 and -0.3 by 2.4. Core speed under the tunnel falls from 1.5 of car speed at x = 1.2 to 1.1 at 2.4.
- Total-pressure profiles through the gap: under the tunnel (y = 0.25) the air nearest the ground keeps 0.9 of free-stream
  energy to x = 2.4, but the layer against the floor is down to 0.5 to 0.8 and is a third of the gap. Under the plank
  (y = 0.08) the whole gap is down to 0.2 to 0.4 by x = 1.9. The gap is 2 to 4 cells deep, as recorded for v94; v95/v96
  showed the floor load changes by only 0.045 with twice the cells, so this is not taken as a mesh artefact.
- Geometry: throat gap 26 to 35 mm against a diffuser exit of 240 mm + ride height: an expansion of about 8 to 1. A
  boundary layer grown over 1.4 m of floor is of the order of 25 mm, most of the gap.

Reading: the floor works as a front-loaded suction peak at the throat entry followed by a long, thin, friction-dominated
channel; too little air passes through it to feed a 240 mm diffuser, so the rear of the floor sits near the base pressure
whatever its shape. That explains why v133, v135, v136 and v139 did not move the rear-axle floor load.

The throat height was last screened on the v39-era car (0 to 20 mm: floor +0.09, cancelled by rear wing and body) and
at 15 mm front on the quick mesh (+5 mm lost 0.03). It has not been tried on the current car at 16 / 45, where the rear
is the limit. v141: throat roof at Z = 20 from XF + 1150 to the diffuser (gap 46 to 55 mm, expansion about 5 to 1),
mouth and diffuser blended to it. Judged on rear-axle floor load and total.

## v141: throat roof raised 20 mm (first pass): floor -0.20. Rejected; the thin gap is not what starves the diffuser

| First pass (650) | Total | Floor | Floor rear axle | Rear wing | CdA |
|---|---|---|---|---|---|
| v137 (same floor as the anchor) | 1.928 | 1.452 | | 0.748 | 1.046 |
| v141 (throat roof at Z = 20) | 1.700 | 1.249 | 0.676 | 0.769 | 1.037 |

The floor loses 0.20, four times the first-pass threshold, and loses along its whole length (rear strips 0.03 to 0.06
against 0.05 to 0.07). More air through a taller gap does not wake the diffuser; the floor simply runs at less suction.
Not settled. The reading after v140 (a friction-dominated channel starving the diffuser) is therefore wrong, or at
least not curable this way: on this car the floor wants the smallest gap it can have. Throat height is closed again.

Seven floor runs in a row (v133, v135, v136, v139, v141 and the two deck pairs) have found nothing. Before another
shape is tried the method itself gets a check it has never had: the PERRINN car, whose component loads are published
in the same convention (total 2.77, drag 1.20), run through this pipeline unchanged. If the pipeline returns about 2.8,
the deficit is our shapes; if it returns much less, part of the benchmark gap is the method.

## Method check: the PERRINN car through this pipeline (first pass): 1.91 against a published 2.77

`tools/reference_car.py` runs a reference car's surface through the same mesh settings, solver, ground, wheel rotation and
scoring as our own car. The PERRINN geometry is used privately and is not in the repository. Attempts 1 and 2 diverged
(iterations 69 and 97) in a few cells behind the rear axle where the model has plates 4 and 10 mm thick against 8 mm
cells; attempt 3 ran to 650 iterations with a cap on local air speed (175 m/s). At the end 122 of 4.42 million cells sit
at the cap, so the cap is not shaping the result.

| Part | Published (luke.cfd) | This pipeline, 650 its | Difference |
|---|---|---|---|
| Front wing | 0.79 | 0.73 | -0.06 |
| Rear wing | 0.99 | 0.99 | 0.00 |
| Floor + diffuser + body | 1.34 - 0.33 = 1.01 | 0.52 | -0.49 |
| Front wheels | -0.01 | -0.16 | -0.15 |
| Rear wheels | -0.01 | -0.16 | -0.15 |
| Total downforce (ClA) | 2.77 | 1.91 | -0.86 |
| Drag (CdA) | 1.20 | 1.35 | +0.15 |

Reading:
- The wings agree, so the scoring convention, reference speed and density are right.
- The pipeline reads 0.86 less downforce and 0.15 more drag on a car whose answer is known. In lap time that is about
  3.8 %, a large part of our 9.9 % gap to the benchmark.
- Two places carry it: the floor (half the published load) and the wheels (lift of 0.16 per axle where the published
  figure is about zero; our own car reads 0.17 and 0.28).

Caveats, so the number is not over-read:
- The run is unsteady (total 1.76 to 2.09 over the last ten samples); a settling extension to 1250 is running.
- Attitude is the same as the published run (model as downloaded, rotated so both contact patches sit on the ground,
  50 m/s, k-omega SST, moving ground, rotating tyre walls), so ride height does not explain the gap.
- The published run differs in: 40 million cells for the half car (ours 4.4 million), two wall layers on most surfaces
  and four on the wings, 10 mm plinths under the tyres (ours: tyre pressed 8 mm into the ground), radiator, intake and
  exhaust flows modelled (ours: none on this model), 1000 + 500 iterations.
- A sealed pocket of cells inside the rear bodywork (x 3.46 to 3.84 m) carries meaningless pressure; it acts on all its
  own walls and cancels to within 0.07.
- One surface split by position: the nose tip counts as front wing, the floor as body.
- Published figures may include friction forces; ours are pressure only (this cannot explain the sign of the gap).

Where the difference sits (650 field): the floor underside averages a pressure coefficient of only -0.1 to -0.55 along
its length under a 15 to 33 mm gap that is 2 to 4 cells deep; tyre lift is spread round the tread (lower front quarter
and the top), not concentrated at the contact wedge.

Consequence: the earlier conclusion from v94 to v96 (floor moves only 0.045 with twice the cells) understated the mesh
dependence; nine times the cells reads 0.5 more floor on this car. Shapes are not judged further until the floor and
wheel readings are re-tested with the cells spent where they matter: next, this same car with the under-floor gap and
the tyre surroundings one level finer and wall layers on the floor.
