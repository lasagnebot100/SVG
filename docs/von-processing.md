# Von Processing zu plotart

Du kennst eine Bibliothek aus Processing und suchst das Gegenstück in plotart? Hier steht es, Funktion für Funktion. Die Grundsprache (`ellipse`, `pushMatrix`, `noise` …) ist fast gleich, auch camelCase-Namen wie `noFill()` funktionieren. Ganze Sketches überträgt das Studio über **„⇄ nach plotart“**.

plotart enthält keinen Code dieser Bibliotheken. Die Verfahren sind eigenständig in Python geschrieben, deshalb heißen manche Dinge anders und einiges fehlt.

## Geomerative – Schrift und Pfade

| Geomerative | plotart |
|---|---|
| `RG.getText()`, `RFont.toShape()` | `text_paths(text, x, y, größe)` |
| `RG.setPolygonizerLength()` + `getPoints()` | `text_points(text, x, y, größe, abstand)` → `(x, y, Richtung)` |
| `getPoint(t)`, `getTangent(t)` | `path_at(linie, t)` → `(x, y, Richtung)` |
| `getPointsInPaths()` | `path_points(linie, abstand)` je Pfad |
| `RG.split()`, `splitPaths()` | `path_part(linie, von, bis)` |
| `union()`, `diff()`, `intersection()` | `shape_union()`, `shape_difference()`, `shape_intersection()` |
| `RG.loadShape("bild.svg")` | `load_svg()`, `draw_svg()` |
| Schrift ohne Datei | `line_text()`, die eingebaute Linienschrift |

```python
size(800, 400)
for x, y, richtung in text_points("Hallo", 400, 260, 200, 8, align=CENTER):
    line(x, y, x + 14 * cos(richtung - HALF_PI), y + 14 * sin(richtung - HALF_PI))
```

## toxiclibs

| toxiclibs | plotart |
|---|---|
| `VerletPhysics2D`, Federn, Anziehung | `Physics()` mit `.spring()`, `.rope()`, `.attract()` |
| `VerletPhysics` (3D) | `Physics3D()` mit `.cloth()`, `.spring()`, `.sphere()`, `.wind()` |
| `Voronoi`, `DelaunayTriangulation` | `voronoi_cells()`, `delaunay()` |
| `Spline2D` | `curve()`, `motion_curve()`, `chaikin()` |
| `LaplacianSmooth` | `smooth_mesh()` |
| `SubdivisionStrategy` | `subdivide_mesh()` |
| Voxel und Isoflächen (`toxi.volume`) | `isosurface()`, `metaballs()` |
| `ColorTheoryStrategy` und Unterklassen | `harmony(farbe, art, anzahl)` |
| `ColorRange`, zufällige Spielarten | `vary_color(farbe, …)` |
| `ColorList.sortBy…` | `sort_colors(farben, "helligkeit")` |
| `ColorGradient` | `color_ramp()`, `linear_gradient()` |

## HE_Mesh

| HE_Mesh | plotart |
|---|---|
| `HEC_Plato`, `HEC_Archimedes`, `HEC_Catalan` | `polyhedron()`, `conway("tI")` |
| `HEC_Geodesic` | `geodesic()` |
| `HEC_IsoSurface` | `isosurface()`, `minimal_surface()` |
| `HEC_RevolvePolygon` | `lathe()` |
| `HES_CatmullClark` | `subdivide_mesh()` |
| `HEM_Extrude` | `extrude_faces()` |
| `HEM_Lattice`, `HEM_Wireframe` | `lattice()`, `mesh_edges()` |
| `HEM_Smooth` | `smooth_mesh()` |
| `HEM_Dual`, `HEM_ChamferEdges` | `conway("d", start=körper)`, `conway("c", start=körper)` |

Speichern als GLB oder OBJ geht über den Export im Studio. Noch ohne Gegenstück: Schneiden mit Ebenen (`HEM_Slice`), Biegen und Verdrehen ganzer Körper (`HEM_Bend`, `HEM_Twist`).

## HYPE

| HYPE | plotart |
|---|---|
| `HGridLayout`, `HHexLayout`, `HCircleLayout`, `HPolarLayout` | `arrange(n, "raster")`, `"waben"`, `"kreis"`, `"spirale"` |
| `HShapeLayout` | `arrange(n, "form", shape=punkte)`, `poisson_disc()` + `point_in_polygon()` |
| `HPackingLayout` | `circle_packing()` |
| `HSphereLayout` | `surface_points()` |
| `HOscillator` | `oscillate(t, von, bis, "sinus")` |
| `HTween` | `keyframes()`, `stagger()` |
| `HColorPool` | `palette()` + `random_choice()` |
| `HPixelColorist` | Farbe aus dem Bild: `load_image()` und `.get(x, y)` |
| `HSwarm`, `HFlowField` | `Flock()`, `streamlines()` |
| `HNoiseLoop` | `loop_noise()` |

## Ani

| Ani | plotart |
|---|---|
| `Ani.to(objekt, dauer, "x", ziel, easing)` | `x = keyframes(frame_count, [(0, start), (60, ziel)], "sanft")` |
| Abfolgen (`AniSequence`) | mehrere Schlüsselbilder in einer Liste |
| versetzter Start vieler Teile | `stagger(t, i, n, overlap)` |

Der Unterschied: In plotart hängt jeder Wert nur von der Zeit ab. Du kannst deshalb an jede Stelle springen, und das Video sieht immer gleich aus.

## Box2D für Processing

| Box2D | plotart |
|---|---|
| `createWorld()`, `setGravity()` | `RigidWorld(gravity=(0, 0.4), bounds=…)` |
| `BodyDef`, `PolygonShape`, `CircleShape` | `.box()`, `.circle()`, `.polygon()`, `.wall()` |
| `RevoluteJoint` | `.pin(a, b, x, y)` |
| `applyLinearImpulse()` | `körper.push(fx, fy)` |
| Kontakte abfragen | `körper.touching` |
| `box2d.step()` | `.step()` |

plotart rechnet in Bildpunkten, eine Umrechnung in Meter ist nicht nötig. Für einige Hundert Körper reicht das, für mehrere Tausend ist Box2D gebaut.

## Weitere

| Bibliothek | plotart |
|---|---|
| **Mesh** (Lee Byron): Voronoi, Delaunay, Hülle | `voronoi_cells()`, `delaunay()`, `convex_hull()` |
| **PGS** | `offset_shape()`, `hatch()`, `skeleton()`, `poisson_disc()`, `circle_packing()` |
| **PeasyCam** | `orbit_control()` |
| **ControlP5** | `param()` |
| **Minim, Sound** | `load_audio()` |
| **PostFX** | `apply_shader()`, `filter()` |

## Quellen

[Geomerative](https://github.com/rikrd/geomerative) · [toxiclibs](https://github.com/postspectacular/toxiclibs) · [HE_Mesh](https://github.com/wblut/HE_Mesh) · [HYPE](https://github.com/hype/HYPE_Processing) · [Ani](https://github.com/b-g/Ani) · [Box2D for Processing](https://github.com/shiffman/Box2D-for-Processing) · [Mesh](https://github.com/leebyron/mesh) · [PGS](https://github.com/micycle1/PGS) · [PostFX](https://github.com/cansik/processing-postfx) · [ControlP5](https://github.com/sojamo/controlp5) · [Minim](https://github.com/ddf/Minim)
