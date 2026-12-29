// Hydra: Kaleidoskop aus Farbwellen
// Eine Quelle (osc) läuft durch Spiegelung, Verzerrung und Drehung zum Ausgang. Alles in () => … wird in
// jedem Bild neu gerechnet, darum wirken die Regler sofort.
setResolution(1080, 1080)

osc(() => plotart.param("Streifen", 14, 1, 60), 0.06, () => plotart.param("Farbversatz", 1.3, 0, 3))
  .kaleid(() => plotart.param("Spiegelungen", 6, 1, 16))
  .modulateRotate(noise(1.5, 0.08), () => plotart.param("Verzerrung", 0.5, 0, 2))
  .mult(shape(100, 0.75, 0.35).scale(1.1))
  .rotate(0, 0.04)
  .contrast(1.15)
  .out()
