---
name: analog-schematic
description: Draw and verify a datasheet-style transistor schematic PNG from a flat SKY130 SPICE subcircuit. Use for analog IC schematics, transistor connectivity diagrams, differential stages, mirrors, and regulator circuits.
---

# Analog schematic

Start with [the example schematic](assets/pair.png), [its netlist](assets/pair.spi) and [the matching placement code](scripts/example.py). Keep the source and installed skill unchanged. Create a separate layout script and output directory for the task.

Use Python 3.10+ with Pillow from `scripts/requirements.txt`. Add this skill's absolute `scripts` directory to PYTHONPATH when running your layout. Set SCHEMATIC_FONT to a bold TTF file if Liberation Sans, DejaVu Sans and Arial are unavailable.

## Read the source

Use [draft.py](scripts/draft.py) to parse one flat .subckt per file. It accepts SKY130 sky130_fd_pr__ X instances for four-terminal nfet and pfet (drain, gate, source, body), three-terminal res (two ends and substrate), and two-terminal cap. Use consistent identifier casing, literal node names and positive integer m= multipliers. Keep parameter tokens intact. For unsupported models or hierarchical designs, obtain the terminal definitions before expanding support. Never silently omit a device or infer an external connection.

## Draw one integrated schematic

1. Inspect the ports and ordered device pins. Identify matched branches, mirrors, stacked devices, shared bias, feedback and compensation. Start with the simplest topology. Reuse verified subcircuits where their roles match.
2. Place the upper and lower supply rails first. Align differential branches at the same height with gates outward and sources joined by a short bar. Center the tail above or below. Face mirror gates inward and use a short drain-to-gate loop. Keep outputs on the right. Leave roughly five symbol widths between branches and three symbol heights between rows.
3. Hand-code coordinates and continuous orthogonal paths. Route around symbols and labels. Keep names on the side opposite the gate. Avoid inventories, a single row of devices, and a separate long bus for every net. A reader should be able to trace a signal with a finger.
4. Instantiate `s = Sheet(input_path, width, height)` from draft. Sizes are logical pixels and PNGs render at twice the dimensions. Set `s.supply_names` to the actual substrate supply names before placing resistors.
5. Call `top, bottom, gate = s.mos(name, x, y, h=-1, flip=False)`. Top and bottom lie 20 pixels from the center. Gate x is x + 40h. Use h=1 for a right gate. PMOS sources default to the top and NMOS sources to the bottom. Use flip=True to exchange them. The body is tied to source or labeled. Use exact instance IDs including X. Placing one device covers every identical parallel instance with matching ordered pins, model and parameters. Check the displayed count.
6. Call `a, b = s.passive(name, x, y, horiz=False, reverse=False)` for endpoints 30 pixels either side of center. The first is above or left. Set reverse=True to swap pin order. Use `s.port(name, x, y, side)` once per external pin. The label side is l, r, t or b. Attach its anchor at (x, y).
7. Use `s.wire(a, (x, y), b)` with as many bends as needed. Terminals, endpoints and bends join any wire they touch. Two wires crossing strictly inside both segments stay separate. Dots mark branches. End rails at actual taps.

## Check before delivery

Call `s.save(output_path)` on a fresh sheet. Fix missing devices, ports, loose ends, opens and shorts at the reported coordinates. Rebuild and recheck after each change. Never bypass validation. It checks the geometry of modeled terminals and wires. Body labels are checked by name. It cannot certify transistor sizing, circuit performance or image readability.

Inspect every saved image. Check label clearance, wire crossings, dot placement, margins and gate approach direction. A wire running through a symbol can pass the terminal checks. Compare with any supplied reference and fix visual errors before returning the PNG and reusable layout code. Report any remaining failures explicitly.
