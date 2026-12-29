"""Real machines: pen plotters (AxiDraw, iDraw, GRBL) and laser cutters (GRBL).

profiles.py  what a machine can do: work area, speeds, pen or laser
motion.py    speed planning with acceleration – for the time estimate and for the EBB board
job.py       a drawing placed on a machine: strokes per pen, checks, time, simulation
gcode.py     the same job as a G-code file
drivers.py   the serial protocols (EBB, GRBL, DrawCore)
virtual.py   simulated boards that understand the same commands (for tests and dry runs)
runner.py    start, pause, resume, stop, pen change
player.py    the simulation as a web page

Nothing moves without PlotRunner.start(), and PlotRunner.stop() works at any time.
"""


class MachineError(Exception):
    """Something is wrong with the machine or the job; the message is meant for the user (German)."""
