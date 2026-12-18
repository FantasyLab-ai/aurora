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
| Lap-time model | 2026 pole laps, ten circuits | Fitted to them (so not an independent check) | partly |
| Settling of full-car runs | Own history | 650 iterations is not enough since the tyre correction; 1250 used | corrected |
| Coarse mesh as a predictor of the standard mesh | Own paired runs | Ranks large effects; gains under about 0.5 point of gap not reliable | partly |

## The car, part by part

| Part | How it is drawn | Checked against | Status | Load carried (v31) |
|---|---|---|---|---|
| Tyres | Cylinders with 45 mm rounded shoulders | Isolated rotating wheel, wind tunnel (figures from memory): lift within 6 %, drag 17 % low | corrected (was square-edged: lift and drag 60-70 % high) | front -0.18, rear -0.26 |
| Wheel rims, hubs | Plain discs; no brake ducts, no covers, no rim detail | nothing | unverified | included above |
| Front wing | Two flaps on a main plane, thin cambered sections of my own definition | nothing | unverified | +0.38 |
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
