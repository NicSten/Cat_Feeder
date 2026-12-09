# Electronics

| Drawing | What | Files |
|---|---|---|
| CF-E-001 | MVP wiring diagram, pin map, harness schedule | `drawings/CF-E-001_wiring.{svg,pdf,png}` |
| CF-E-002 | Rough component placement (side elevation, base plan, bay layout) | `drawings/CF-E-002_placement.{svg,pdf,png}` |

The build, bring-up and coding guide is [`docs/electronics-build-manual.md`](../docs/electronics-build-manual.md).

## Regenerating the drawings

Both drawings are generated, so edit the scripts rather than the SVGs.

```
# wiring diagram (no dependencies)
python3 tools/wiring_diagram.py drawings/CF-E-001_wiring.svg

# placement: first export outlines from the CAD (needs cadquery + shapely), then draw
cd ../mechanical/source && python3 ../../electronics/tools/export_silhouettes.py ../../electronics/tools/feeder_silhouettes.json
cd ../../electronics && python3 tools/placement_drawing.py tools/feeder_silhouettes.json drawings/CF-E-002_placement.svg

# PDF/PNG (pip install cairosvg)
python3 -c "import cairosvg as c; c.svg2pdf(url='drawings/CF-E-001_wiring.svg', write_to='drawings/CF-E-001_wiring.pdf')"
```

Re-run the placement export whenever `mechanical/source/feeder.py` changes so the outlines follow the enclosure.
