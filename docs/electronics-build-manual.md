# Cat Feeder: Electronics Wiring & MVP Build Manual

_Rev B, 2026-12-09 (Concept A enclosure, front light bar added). Drawings: [CF-E-001 wiring](../electronics/drawings/CF-E-001_wiring.pdf), [CF-E-002 placement](../electronics/drawings/CF-E-002_placement.pdf)._

## Overview

The MVP is one ESP32 DevKitC on a single 5 V USB-C rail driving five loads: the 28BYJ-48 rotor stepper (through a ULN2003 board), the MG90S lid servo, the A3144 rotor-home hall sensor, the 134.2 kHz FDX-B reader (on its own 9 V boost), and a manual-feed button plus status LED. Everything except the motors, sensor and reader lives in the rear electronics bay of `base_rear`, as the CAD already plans.

**What the MVP does:** homes the rotor on the hall flag, dispenses N portions (60° each) on a Wi-Fi/NTP schedule or a button press, reads the cat's chip, and closes the lid when a chip not on the allow-list is present. Firmware is flashed in phases (core feeding, then cat access, then the web page; see `docs/FEATURE_PHASES.md`). Weighing and hopper level are later, locked phases; pins are reserved for them.

**Assumptions and substitutions** (swap freely from your parts bin):

- **Board:** ESP32 DevKitC (WROOM-32), per the CAD standoffs. Any ESP32 dev board works if you re-map pins; an Uno/Nano works for bench testing but has no Wi-Fi and only one hardware UART, so it is not the target.
- **Time:** NTP over Wi-Fi. No RTC in the MVP; a DS3231 on I²C (GPIO 21/22) is the fallback if Wi-Fi is unreliable where the feeder sits.
- **RFID reader power:** most WL-134-style FDX-B modules want 9 V (some accept 5 V). The MVP boosts 5 V to 9 V with an MT3608. If your module's label or listing says 5 V, delete the boost and feed it from the 5 V rail.
- **Hall sensor:** A3144 (digital, open-collector, needs 4.5 V minimum). If you use an SS49E (analog) instead, power it from 3.3 V and read it on an ADC1 pin.
- **Servo:** MG90S (metal gear). An SG90 is electrically identical but weaker and noisier.
- **No custom PCB.** Passives, the boost and the connectors go on a small perfboard "power/IO board" (PCB1) in the bay.

## Bill of materials (MVP electronics)

The first seven lines are already in the Cat Feeder BOM sheet; everything from the power supply down is new. Ref designators match CF-E-001.

| Ref | Qty | Part | Spec / notes | Substitute from parts bin |
| --- | --- | --- | --- | --- |
| U1 | 1 | ESP32 DevKitC V4 | WROOM-32, 55 × 28 mm, fits the CAD standoffs | Any ESP32 dev board (re-map pins) |
| M1 | 1 | 28BYJ-48 stepper, 5 V | 5-wire unipolar, JST-XH lead | 12 V version only with a 12 V rail |
| U2 | 1 | ULN2003 driver board | 35 × 32 mm, IN1–IN4 + 5–12 V | Bare ULN2003A DIP on the perfboard |
| M2 | 1 | MG90S micro servo | 4.8–6 V, ~0.7–1 A stall | SG90 |
| H1 | 1 | A3144 hall switch, TO-92 | Unipolar, open-collector, 4.5–24 V | SS49E on 3.3 V + ADC1 pin |
| U3 | 1 | 134.2 kHz FDX-B reader + coil | WL-134 style, TTL UART 9600 baud, TX only | Any ISO 11784/85 module with UART out |
| J1 | 1 | USB-C 5 V breakout | **Must have 5.1 kΩ CC pull-downs** or a C-to-C charger gives 0 V | Add two 5.1 kΩ resistors CC1/CC2 to GND |
| PS1 | 1 | USB-C power adapter | 5 V, 3 A (15 W) minimum | Any 5 V 3 A charger + C cable |
| U4 | 1 | MT3608 boost module | Set to 9.0 V for the reader | Delete if the reader is a 5 V model |
| F1 | 1 | PTC resettable fuse | 2.5 A hold (e.g. MF-R250) in series with VBUS | 3 A inline blade fuse |
| D1 | 1 | SS14 / 1N5819 Schottky | 5 V rail into DevKitC 5V pin, blocks back-feed into your PC | Any 1 A Schottky |
| D2 | 1 | BAT54 / 1N5819 Schottky | RFID TX level shifter (diode + pull-up) | 1N4148 (works, lower margin) |
| C1 | 1 | 1000 µF 10 V electrolytic | Bulk on the 5 V rail at PCB1 | 470–2200 µF |
| C2 | 1 | 470 µF 10 V electrolytic | At the servo connector | 220 µF minimum |
| C3 | 1 | 100 µF 16 V electrolytic | Boost output, at reader power | 47–220 µF |
| C4–C6 | 3 | 100 nF ceramic | Hall supply, button debounce, reader supply | — |
| L1 | 1 | Ferrite bead or 10 µH inductor | Between boost output and reader VCC | — |
| R1 | 1 | 10 kΩ | Hall output pull-up to 3.3 V | 4.7–10 kΩ |
| R2 | 1 | 10 kΩ | RFID RX pull-up to 3.3 V (with D2) | — |
| R3 | 1 | 220 Ω | Servo signal series resistor | 100–470 Ω |
| R4 | 1 | 330 Ω | Status LED | 220 Ω–1 kΩ |
| SW1 | 1 | 12 mm momentary push button, panel mount | Manual feed, rear wall | Any NO tactile switch |
| LED1 | 1 | 3 mm or 5 mm LED | Status, rear wall | — |
| LED2 | 2 | WS2812B LED (single pixels or a 2-LED strip cut) | Front status light behind the hood light-bar slot, with a light pipe or diffuser | Any 5 V addressable RGB LED; set `LIGHTBAR_PIXELS` |
| R5 | 1 | 330 Ω | WS2812B data series resistor | 220–470 Ω |
| C7 | 1 | 100 nF ceramic | At the WS2812B supply | — |
| PCB1 | 1 | Perfboard, ~40 × 60 mm | Power/IO board in the bay | Small breadboard (bench only) |
| — | 1 set | Connectors | 2.54 mm headers + Dupont housings, or JST-XH 2/3/5-pin | Screw terminals for power |
| — | ~2 m | Wire | 22 AWG red/black for 5 V and 9 V; 26–28 AWG for signals | Ribbon cable for signals |
| — | 1 | 28BYJ-48 extension | 5-pin JST-XH, ~30 cm (motor lead is ~24 cm) | Splice and heat-shrink |
| — | 1 | Servo extension | 3-pin, ~30 cm | Splice |
| — | — | Heat-shrink, cable ties, double-sided foam tape | Mount ULN2003 and PCB1 on the bay cover | M2 standoffs |

**Bench-only extras:** breadboard, jumper wires, a multimeter, and ideally a bench supply with current limit (5.0 V, 2.5 A).

**Later phases (pins reserved):** HX711 + 1–5 kg load cell under the bowl (GPIO 35/19), IR reflective sensor for hopper level (GPIO 39), DS3231 RTC or 0.96″ OLED on I²C (GPIO 21/22).

## Wiring diagram and pin map

![CF-E-001 wiring diagram](../electronics/drawings/CF-E-001_wiring.png)

| Signal | ESP32 GPIO | DevKitC pin | Goes to | Notes |
| --- | --- | --- | --- | --- |
| Stepper IN1 | 25 | J2-9 | U2 IN1 → blue | Half-step sequence in firmware |
| Stepper IN2 | 26 | J2-10 | U2 IN2 → pink | |
| Stepper IN3 | 27 | J2-11 | U2 IN3 → yellow | |
| Stepper IN4 | 33 | J2-8 | U2 IN4 → orange | |
| Servo signal | 13 | J2-15 | M2 orange, via R3 220 Ω | LEDC PWM, 50 Hz |
| Rotor home | 32 | J2-7 | H1 pin 3 (OUT) | R1 10 k to 3V3; LOW = magnet |
| RFID data | 16 (UART2 RX) | J3-12 | U3 TX via D2 BAT54 | R2 10 k to 3V3; 9600 8N1 |
| Feed button | 4 | J3-13 | SW1 to GND | Internal pull-up, C5 100 nF |
| Status LED | 23 | J3-2 | LED1 via R4 330 Ω | |
| Light bar | 18 | J3-9 | LED2 DIN via R5 330 Ω | WS2812B; 3.3 V data drives 5 V pixels fine at this length |
| 5 V in | — | J2-19 (5V) | +5V rail via D1 SS14 | Blocks back-feed into the USB port |
| GND | — | J2-14 | Star ground on PCB1 | |
| Reserved | 21, 22, 35, 19, 39 | J3-6, J3-3, J2-6, J3-8, J2-4 | Later phase | I²C, HX711, hopper level |

Strapping pins 0, 2, 5, 12 and 15 are left free, so nothing on the harness can stop the board from booting or flashing.

**Power budget (5 V rail):**

| Load | Typical | Peak |
| --- | --- | --- |
| ESP32 + Wi-Fi | 120 mA | 500 mA (TX bursts) |
| 28BYJ-48 via ULN2003, half-step | 200 mA | 250 mA |
| MG90S | 150–300 mA moving | ~1 A stall |
| FDX-B reader (9 V via boost, ~85 %) | ~150 mA | ~220 mA |
| A3144, LED | 10 mA | 10 mA |

Worst case with everything at once is about 2 A. The firmware never runs the stepper and servo together, which keeps the real peak near 1.7 A. A 5 V 3 A USB-C adapter covers it with margin, and C1 + C2 ride through the servo's start-up spikes.

**Three wiring details that matter:**

- **USB-C CC resistors.** A USB-C source only turns on 5 V if it sees 5.1 kΩ from CC1 and CC2 to GND. Many bare breakouts omit them. If a C-to-C cable gives 0 V, add the two resistors.
- **RFID level shift.** The reader's TX level is undocumented (3.3 or 5 V depending on the batch). D2 plus R2 makes a one-way shifter that is safe for either: the module can only pull GPIO16 low, and R2 pulls it up to 3.3 V.
- **Hall supply.** The A3144 needs at least 4.5 V, so it runs from 5 V. Its output is open-collector, so pulling it up to 3.3 V keeps the ESP32 pin safe.

## Component placement

![CF-E-002 placement drawing](../electronics/drawings/CF-E-002_placement.png)

Outlines are projected from `feeder.py` v1. Placement is rough on purpose because the enclosure is being restyled in parallel.

| Part | Where it goes | Constraint to keep in the restyle |
| --- | --- | --- |
| ESP32, ULN2003, PCB1, MT3608 | Rear electronics bay in `base_rear`, under the vented cover | Bay ≥ 124 × 122 × 23 mm clear (Concept A). ESP32 hangs from the 4 existing M2 standoffs; the other boards sit on the cover with foam tape |
| USB-C breakout | Bay rear wall cutout (already in CAD) | 2 × M2 standoffs, 13 mm pitch |
| Feed button, status LED | Bay rear wall | Ø12 and Ø5 teardrop holes at z = 14 (in CAD v2) |
| Front light bar (LED2) | Behind the 60 × 4 mm slot above the RFID window | Needs a light pipe or diffuser; W8 runs with the servo cable up inside the hood |
| 28BYJ-48 stepper | +X face of the metering housing, in the tower | Motor lead (~24 cm) is short of the bay; add a 30 cm extension |
| A3144 hall sensor | `hall_bracket` on the −X housing face, over the flag magnet | 3 wires down the tower |
| MG90S servo | Outside of `hood_side_right`, on the lid axis | Lead drops through the Ø8 hole at (88, −8) into the base channel |
| FDX-B reader | Pocket under `base_front`, front right | Keep it and its cable ≥ 60 mm from the stepper wiring |
| Antenna coil | Groove in `coil_frame` around the feeding window | ~150 × 101 mm loop; no metal screws nearby except the 4 frame screws |

**Cable routes:** stepper + hall harness (W1, W3) go up the Ø14 tower cable hole at (0, 185). Servo + RFID harness (W2, W4) run in the 8 × 5 mm underside channel at x = 88 from the front pocket into the bay. Keep those two bundles apart so the stepper's switching edges stay out of the 134 kHz receiver.

## Assembly

Build it on the bench first, prove each subsystem, then move it into the printed base.

**Stage 1: bench harness**

1. Check the reader's rated voltage on its label or listing. If it is 5 V, skip U4, L1 and C3 and feed it from +5V.
2. Power the MT3608 alone from 5 V. Turn its trimmer until the output reads **9.0 V** with no load, before anything is connected to it.
3. Build PCB1 on perfboard: F1 in series with VBUS, C1 across the 5 V rail, D1 (anode on +5V, cathode to the ESP32 5V pin), R1 and R2 pull-ups to the ESP32 3V3 pin, D2 (cathode toward the reader), R3 in series with the servo signal, C5 across the button. Use 2.54 mm headers or JST-XH for each off-board cable.
4. Make one star ground point on PCB1. Run the USB-C GND, the ULN2003 GND, the servo GND and the boost GND to it separately.
5. Wire the ULN2003 IN1–IN4 to GPIO 25, 26, 27, 33. Put the board's power jumper ON. Plug in the 28BYJ-48.
6. Wire the servo: orange to R3 → GPIO 13, red to +5V, brown to GND. Put C2 across red/brown at the servo end.
7. Wire the A3144 (flat face toward you, legs down: 1 VCC, 2 GND, 3 OUT): VCC to +5V, GND to GND, OUT to GPIO 32 with R1 to 3V3. Add C4 across VCC/GND at the sensor.
8. Wire the reader: VCC to +9V (through L1), GND to GND, TX to D2. Solder the coil to the ANT pads. Add C6 at the reader.
9. Wire SW1 between GPIO 4 and GND, and LED1 + R4 from GPIO 23 to GND.
10. Do not plug in the USB-C supply yet. Go to Bring-up.

**Stage 2: install in the feeder (after bring-up passes)**

1. Cut the cables to the harness schedule lengths (CF-E-001), with 2–3 cm of service loop at each end. Twist the motor bundle and the RFID bundle separately.
2. Mount the ESP32 on the 4 bay standoffs (M2). Fix PCB1, the ULN2003 and the MT3608 to the bay cover with foam tape, as laid out in CF-E-002 View C. Fit the USB-C breakout with the receptacle in the rear-wall cutout.
3. Fit SW1 and LED1 in the rear-wall holes. Glue the WS2812B pixels behind the hood light-bar slot and run W8 with the servo cable.
4. Route W1 (stepper) and W3 (hall) up the Ø14 tower cable hole before the tower goes on the base. Route W2 (servo) and W4 (RFID) along the x = 88 channel and through the drop hole, then tape the channel closed.
5. Wind the coil in the `coil_frame` groove and bring its leads through the Ø5 hole to the reader pocket.
6. Follow the mechanical assembly order in `mechanical/README.md` for everything else. Check that no wire touches the rotor, the flag or the lid sweep.
7. Repeat the bring-up smoke test with the cover off before closing the bay.

## Bring-up

One rail and one subsystem at a time. Stop and fix before moving on.

| # | Step | Pass condition |
| --- | --- | --- |
| 1 | Ohm check, unpowered: +5V, +9V, 3V3 to GND | No short (> 100 Ω after the caps charge) |
| 2 | Bench supply 5.0 V, 500 mA limit; ESP32, servo and motor unplugged | Draw < 50 mA. +9V reads 9.0 V |
| 3 | Plug in the reader | Draw rises ~100–200 mA. A chip at the coil blinks the module LED (if fitted) |
| 4 | Plug in the ESP32, flash over its micro-USB with the 5 V rail **off** | Console prints `== Cat Feeder MVP ==` |
| 5 | 5 V rail on, unplug micro-USB, plug it back in | Board stays up; nothing gets warm |
| 6 | `hall`, wave the flag magnet past the sensor | `MAGNET` only while the magnet is within ~3 mm |
| 7 | Plug in the motor, limit 1.5 A, `jog 679` | Shaft turns 60° smoothly. Buzzing without turning = check IN/colour order |
| 8 | `home` | Rotor turns until the flag passes the sensor, then stops; `status` shows `homed=1` |
| 9 | `feed 6` | One full turn, hall edge seen once, no `jam?` fault |
| 10 | Plug in the servo (horn off), `servo 20`, `servo 88`, then `lid auto` | Moves slowly both ways, goes quiet ~1 s after stopping |
| 11 | `learn`, present your cat's chip (or a test FDX-B tag) | `[rfid] learned 985 …`. A different tag prints `NOT allowed` and the lid closes |
| 12 | Switch to the USB-C 5 V 3 A adapter, `feed 4` while triggering the lid | No brown-out reset (banner does not reprint) |

If the RFID reads only at 1–2 cm, the coil is mistuned. Match its inductance to the module's original coil, keep motor wiring away from it, and swap the frame screws for nylon.

## Getting the code running

The starter firmware is the PlatformIO project in [`firmware/feeder`](../firmware/feeder). It does the whole MVP loop: homing, portion dispensing, NTP schedule, button feed, RFID allow-list and lid control, plus a serial console for bring-up.

**Set up (once):**

1. Install VS Code and the PlatformIO IDE extension (or `pip install platformio` for the CLI).
2. `git clone https://github.com/NicSten/Cat_Feeder.git`, then open `firmware/feeder` in VS Code.
3. Copy `include/secrets.h.example` to `include/secrets.h` and fill in your Wi-Fi SSID and password (git-ignored). Without it the build works with Wi-Fi off.
4. If the ESP32 does not show up as a serial port, install the CP210x or CH340 USB driver, whichever chip your DevKitC has.

**Build, flash, monitor:**

```
pio run -e phase1 -t upload            # first bring-up: rotor, button, LED, schedule
pio run -e phase2 -t upload            # + RFID reader and lid servo
pio run -e esp32dev -t upload          # newest phase (3: + web page)
pio device monitor                     # 115200 baud console
pio run -e esp32dev_nowifi -t upload   # bench build, no Wi-Fi/schedule
pio test -e native                     # host unit tests: RFID parser
bash tests/host/run.sh                 # host tests: control, schedule, lid rule, phases
```

If the upload stalls at `Connecting…`, hold BOOT on the DevKitC until it starts writing.

**Code layout:**

| File | What it does |
| --- | --- |
| `include/config.h` | Pin map (matches CF-E-001), steps per portion, step rate, servo angles and speed, lid timings, time zone |
| `src/rotor.cpp` | Non-blocking half-step driver, hall homing, jam watchdog (no hall edge for 1.25 revs = fault) |
| `src/lid.cpp` | Rate-limited servo motion (40°/s), detaches after each move so it does not hum |
| `src/fdxb.cpp` | Parser for the reader's 30-byte frame with XOR checksum; prints the 15-digit chip number |
| `src/policy.cpp` | Lid decision rule and feeding schedule as pure code, unit-tested on the host |
| `src/main.cpp` | Wiring it together: button, RFID allow-list, LED, serial console, web page, settings saved in NVS |

**Web page:** with Wi-Fi set up, open `http://catfeeder.local` (or the IP that `status` prints) on your phone. It shows rotor, lid, portions fed today and the last chip, and has buttons for Feed now, Home, schedule add/clear, Learn chip, Forget chips, and lid Auto / Hold open / Hold closed. It has no login, so keep it on your home network.

**Console commands** (type `help`): `status`, `home`, `feed N`, `jog N`, `spp N`, `hall`, `lid open|close|auto`, `servo DEG`, `learn`, `forget`, `sched add HH:MM N`, `sched clear`, `reboot`.

**Behaviour as shipped:**

- Boots, opens the lid, homes the rotor.
- Default schedule 07:00 and 18:00 (Central time), 4 portions (1/8 cup) each. Change with `sched clear` then `sched add`; survives reboots.
- Short press on FEED = 1 portion. Hold 2 s = re-home (clears a jam fault).
- Empty allow-list = every cat allowed. After `learn`, a chip not on the list closes the lid, but only if no allowed chip was read in the last 1 s. The lid reopens 5 s after the foreign chip is gone.
- The stepper pauses while the lid moves, so the two motors never draw current together.
- Reader frames are ignored while the rotor turns (`RFID_IGNORE_WHILE_MOVING`), so stepper noise can't produce false reads. The lid keeps its state during a feed.
- LED: short heartbeat = OK, slow blink = no Wi-Fi, solid = moving, fast blink = fault.
- Front light bar: green for 2 s when an allowed chip reads, red while the lid is closed against a foreign chip, blue while dispensing, amber blink on a fault, off otherwise. Brightness is `LIGHTBAR_BRIGHTNESS` (40/255).

**Calibrate (once, with your kibble):**

1. Servo angles: horn off, `servo 20` / `servo 88`, fit the horn at open, adjust until open and closed are right. Put the numbers in `LID_OPEN_DEG` / `LID_CLOSED_DEG`, reflash, `lid auto`.
2. If homing stops with a pocket misaligned to the throat, set `HOME_OFFSET_STEPS`.
3. Fill the hopper, `feed 32` into a container, weigh it. The rotor is volumetric (679 steps = exactly 60°), so only change `spp N` if you want a different effective portion.
4. If the motor skips with a full hopper, lower `STEP_RATE_HZ` to 350.

**Later-phase ideas (locked):** MQTT or Home Assistant for logs, a per-cat feed log, and the HX711 bowl scale to confirm a portion landed.

## Risks and open items

- **Reader voltage and TX level are unknown** until you check your module. The boost and diode shifter cover both cases; confirm before powering.
- **RFID noise.** The stepper and a switching boost sit near 134 kHz harmonics. If range drops while the motor runs, add the ferrite, keep the bundles apart, and read tags only while the rotor is idle.
- **Lid pinch.** 40°/s close plus the magnetic breakaway is the MVP safety. The TPU edge strip is still recommended.
- **CAD still open:** optional bosses on the bay cover for PCB1, ULN2003 and MT3608, and a light pipe behind the hood light bar.
- **Motor lead length.** The stock 28BYJ-48 lead does not reach the bay; plan for the 30 cm extension.
