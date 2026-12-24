# Analog schematic

An agent skill for drawing transistor-level SKY130 schematics. The agent places the devices and routes wires in Python. A small Pillow library checks the connections against the SPICE pin list before it writes a PNG.

![Worked differential stage with a mirror load and output capacitor](assets/pair.png)

## Install and try it

Clone the repository into your skills directory, or point an agent at [SKILL.md](SKILL.md). The commands below use a separate virtual environment and assume Python 3.10 or later.

```sh
git clone https://github.com/smldis/analog-schematic.git ~/.agents/skills/analog-schematic
cd ~/.agents/skills/analog-schematic
python3 -m venv ~/.venvs/analog-schematic
. ~/.venvs/analog-schematic/bin/activate
python -m pip install -r scripts/requirements.txt
python scripts/test_draft.py
python scripts/example.py /tmp/pair.png
```

Install Liberation Sans or DejaVu Sans, or set `SCHEMATIC_FONT` to the path of a bold TrueType font. Restart your agent if it discovers skills at startup.

> Use $analog-schematic to draw amplifier.spi as a datasheet-style PNG. Verify all connections, inspect the result and save the layout script.

## Adapt the example

Read [pair.spi](assets/pair.spi) alongside [example.py](scripts/example.py). For a new circuit, write a layout script in your project and run it with the toolkit on your import path.

```sh
PYTHONPATH="$HOME/.agents/skills/analog-schematic/scripts" python my_layout.py
```

The parser accepts one flat subcircuit containing SKY130 primitive X instances for MOSFETs, three-terminal resistors and two-terminal capacitors. See [the skill](SKILL.md) for terminal conventions and limitations. The checker verifies wire geometry against the parsed circuit. Visual review remains essential, especially at crossings and around labels. No PDK installation or simulator is needed.
