"""Algorithm toolkit for generative art – registered as sketch functions on import.

growth.py      differential growth, DLA, space colonization
simulation.py  Verlet physics, boids, cellular automata, reaction–diffusion,
               slime mould (Physarum)
patterns.py    wave function collapse, Truchet, Delaunay, TSP art, contours,
               evenly spaced streamlines, L-systems, circle packing
mathart.py     curves, function plots & numerical integration, ODEs & attractors,
               fractals (Mandelbrot, Julia, Newton, IFS, flames), domain colouring
layout.py      rectangle tilings, grid worms, even points on surfaces
automata.py    cellular automata with many states and in 3D, falling sand, sandpiles, snow crystals
city.py        harbour cities for line drawings
life.py        particle life, primordial particles, Lenia
motion.py      turmites (Langton's ant), kinematic chains, phase separation (Cahn-Hilliard)
meshes.py      polyhedra, Conway operators, geodesic domes, subdivision, lattices, minimal surfaces
meshfile.py    3D models from STL, OBJ and OFF files
organic.py     isosurfaces, metaballs, growing surfaces, phyllotaxis
rigid.py       rigid bodies with collisions, particles and cloth in 3D, convex hull
physics.py     lightning (dielectric breakdown), fluids, soft bodies
lettering.py   single-line font, points and pieces of paths, growing tendrils
compose.py     colour harmonies, arrangements, keyframes
ornament.py    tilings (Archimedean, Spectre, Penrose), star patterns, wallpaper groups, Chladni
analog.py      photograms, ink lines, wave lines, motion curves
engrave.py     guilloche, engraving, halftone, lens distortion, morphing, ASCII
worlds.py      eroded terrain with rivers, planets, caves, dungeons
textile.py     weaves, tartans, sashiko, brick bonds
penlines.py    line styles for pens: ribbons, cloth, curved hatching, multi-scale Truchet, nested polygons
technical.py   circuit boards, isometric boxes
scenery.py     ordered dithering, hillshading, glass lights
emergence.py   SmoothLife, Eden growth, percolation, medial axis
databend.py    JPEG and raw-data glitches, datamoshing, smearing along noise
glitch.py      pixel sorting, channel shift, slice glitches, slit scan, weighted Voronoi stippling
material.py    watercolour, paper marbling, domain-warped noise

Everything is pure Python (numpy/scipy are used for speed when available) and
deterministic: functions that need randomness use the sketch's seeded generator.
"""
from . import analog, automata, city, compose, databend, emergence, engrave, glitch, growth, layout, lettering, life, material, mathart, meshes, meshfile, motion, organic, ornament, patterns, penlines, physics, rigid, scenery, simulation, technical, textile, worlds  # noqa: F401  (registers the tools)
