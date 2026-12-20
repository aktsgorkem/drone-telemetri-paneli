# Calculations Used

## Distance between two GPS points (haversine)

The Earth is treated as a sphere (R = 6,371 km):

```
a = sin²(Δφ/2) + cos φ1 · cos φ2 · sin²(Δλ/2)
d = 2R · arcsin(√a)
```
φ is latitude, λ is longitude (radians). For drone flights of a few kilometres the error is in the centimetre range.

Sanity check: 1° of latitude ≈ 111.2 km (verified in the tests).

## Local coordinates (metres)

To draw the route, every point is converted to (east, north) metres relative to the takeoff point:
- north = haversine distance of the latitude difference, at the same longitude
- east = haversine distance of the longitude difference, at the same latitude

## Speed

If the log has no speed column, speed is computed from two consecutive points:
```
v_horizontal = distance / Δt        v_vertical = Δaltitude / Δt
```
A 3-sample moving average is applied to reduce GPS noise.

## Battery

```
use (%/min) = (battery_start − battery_end) / duration_min
full-battery time (min) = 100 / use
```
This estimate depends on how the flight was flown: windy weather and fast flying shorten it.

## Phase detection

| Condition | Phase |
|---|---|
| altitude < 1 m | Ground |
| vertical speed > 0.5 m/s | Climb |
| vertical speed < −0.5 m/s | Descent |
| horizontal speed > 1.5 m/s | Cruise |
| otherwise | Hover |

Pieces shorter than 2 seconds are merged into the neighbouring phase (to ignore short flips caused by noise).

## Why a fast-descent alert?

A multirotor that descends quickly and straight down into its own propeller wash can lose lift
("vortex ring state"). That's why it's recommended to limit the vertical descent rate or move sideways
while descending.
