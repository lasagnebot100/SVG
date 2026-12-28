"""Bausteine: Lichtspuren (Shader)"""
size(800, 800)
animation(frames=180, fps=30)
palette_farben = palette("neon")
spur_shader = create_shader("""
uniform float bleiben;
uniform float drehung;
uniform float zoom;
uniform float hell;

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 seite = vec2(iResolution.x / iResolution.y, 1.0);
    vec2 p = (uv - 0.5) * seite;
    float c = cos(drehung), s = sin(drehung);
    p = mat2(c, -s, s, c) * p / zoom;
    vec3 neu = texture(iChannel0, uv).rgb, alt = texture(iChannel1, 0.5 + p / seite).rgb;
    vec3 grund = texture(iChannel0, vec2(0.002)).rgb;             // die Ecke gilt als Hintergrund
    alt = mix(grund, alt, bleiben);
    fragColor = vec4(hell > 0.5 ? max(neu, alt) : min(neu, alt), 1.0);
}
""")
letztes = [None]
effekt_gluehen = create_shader("""
uniform float staerke;
uniform float groesse;
uniform float zeit;

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 seite = vec2(iResolution.x / iResolution.y, 1.0);      // gleicht das Seitenverhältnis aus
    vec3 col = texture(iChannel0, uv).rgb, licht = vec3(0.0);
    for (int i = 0; i < 48; i++) {                    // helle Stellen ringsum einsammeln
        float r = sqrt((float(i) + 0.5) / 48.0), w = float(i) * 2.39996;
        vec3 c = texture(iChannel0, uv + 0.06 * groesse * r * vec2(cos(w), sin(w)) / seite).rgb;
        licht += c * smoothstep(0.2, 0.9, max(c.r, max(c.g, c.b))) * (1.0 - r);
    }
    fragColor = vec4(1.0 - (1.0 - col) * exp(-licht / 8.0 * staerke), 1.0);
}
""")
regler = param("Glühen", 0.7, 0, 2)


def draw():
    background("#0a0a14")
    zeit = 360 * t
    rechnen = zeit * 3
    funktion = sin(radians(rechnen))
    umgerechnet = map_range(funktion, -1, 1, 90, 290, clamp=True)
    kreispunkte = [((width / 2) + umgerechnet * cos(radians(zeit + 360 * k / 5)), (height / 2) + umgerechnet * sin(radians(zeit + 360 * k / 5))) for k in range(5)]
    no_stroke()
    for i, (x, y) in enumerate(kreispunkte):
        anteil = i / max(1, len(kreispunkte) - 1)
        farbton = color_ramp(palette_farben, constrain(anteil, 0, 1), "oklab")
        fill(farbton)
        circle(x, y, 26)
    if letztes[0] is not None:
        apply_shader(spur_shader, iChannel1=letztes[0], bleiben=0.965, drehung=radians(1.5), zoom=1.006, hell=1)
    letztes[0] = snapshot(1)
    apply_shader(effekt_gluehen, staerke=regler, groesse=max(0.01, 1), zeit=0)


# plotart-bausteine 1 e52e6d3a2927 (für die Baustein-Ansicht im Studio, bitte nicht ändern)
#: {"version":1,"title":"Bausteine:\u0020Lichtspuren\u0020(Shader)","nodes":[{"id":"n1","type":"zeit","x":-1668,"
#: y":-79,"values":{}},{"id":"n2","type":"funktion","x":-1112,"y":-79,"values":{"fn":"sin"}},{"id":"n3","type":"u
#: mrechnen","x":-834,"y":-200,"values":{"a1":-1,"b1":90,"b2":290}},{"id":"n4","type":"kreispunkte","x":-556,"y":
#: -335,"values":{"anzahl":5}},{"id":"n5","type":"nummer","x":-834,"y":70,"values":{}},{"id":"n6","type":"palette
#: ","x":-556,"y":-93,"values":{"palette":"neon"}},{"id":"n7","type":"kreise","x":-278,"y":-335,"values":{"groess
#: e":26}},{"id":"n8","type":"nachleuchten","x":-278,"y":-93,"values":{"drehung":1.5,"zoom":1.006,"bleiben":0.965
#: }},{"id":"n9","type":"shader_effekt","x":-278,"y":121,"values":{"staerke":0.7}},{"id":"n10","type":"regler","x
#: ":-556,"y":93,"values":{"name":"Glühen","wert":0.7,"min":0,"max":2}},{"id":"n11","type":"bild","x":0,"y":-163,
#: "values":{"hintergrund":"#0a0a14","bilder":180}},{"id":"n12","type":"rechnen","x":-1390,"y":-93,"values":{"op"
#: :"*","b":3}}],"links":[{"from":["n1","winkel"],"to":["n12","a"]},{"from":["n12","wert"],"to":["n2","a"]},{"fro
#: m":["n2","wert"],"to":["n3","wert"]},{"from":["n3","wert"],"to":["n4","radius"]},{"from":["n1","winkel"],"to":
#: ["n4","drehung"]},{"from":["n4","punkte"],"to":["n7","punkte"]},{"from":["n5","anteil"],"to":["n6","stelle"]},
#: {"from":["n6","farbe"],"to":["n7","farbe"]},{"from":["n7","ebene"],"to":["n11","ebene1"]},{"from":["n8","ebene
#: "],"to":["n11","ebene2"]},{"from":["n10","wert"],"to":["n9","staerke"]},{"from":["n9","ebene"],"to":["n11","eb
#: ene3"]}]}
