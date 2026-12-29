"""Kurs: Shader mit GLSL."""
from ..model import Course

COURSE = Course("shader", "Shader mit GLSL", "glsl", 2,
                "Eine kleine Funktion, millionenfach zugleich ausgeführt: Verläufe, Formen, Muster, Noise und Glühen, alles in Echtzeit.",
                goal="Du schreibst eigene Shader, die auf der Grafikkarte laufen, und kannst sie in Skizzen einbauen.", order=50)

VOID = "void mainImage(out vec4 fragColor, in vec2 fragCoord) {\n"

COURSE.lesson("bildpunkt", "Eine Funktion für jeden Bildpunkt", "mainImage, fragCoord", """
Ein Shader zeichnet keine Formen. Er beantwortet für **jeden Bildpunkt** eine Frage: Welche Farbe hast du?
`fragCoord` ist der Ort des Punktes in Pixeln, links unten ist (0, 0). Geteilt durch `iResolution.xy` liegen beide Werte zwischen 0 und 1:
```
vec2 uv = fragCoord / iResolution.xy;
```
`fragColor` ist die Antwort: Rot, Grün, Blau und Deckkraft, jeweils von 0.0 bis 1.0. Kommazahlen brauchen immer einen Punkt.
""", VOID + '''    vec2 uv = fragCoord / iResolution.xy;
    fragColor = vec4(0.1, 0.4, 0.8, 1.0);
}
''', "Mach daraus einen Verlauf, der sich nach rechts und nach oben ändert.",
"Setz uv.x und uv.y als zwei der drei Farben ein: vec4(uv.x, uv.y, 0.6, 1.0)", VOID + '''    vec2 uv = fragCoord / iResolution.xy;
    fragColor = vec4(uv.x, uv.y, 0.6, 1.0);
}
''', [("Die Farbe ändert sich nach rechts", lambda k: k.across()), ("Die Farbe ändert sich nach oben", lambda k: k.down())])

COURSE.lesson("mischen", "Farben mischen", "mix, vec3", """
`vec3` hält drei Zahlen, zum Beispiel eine Farbe. `mix(a, b, t)` mischt: Bei `t = 0.0` kommt `a` heraus, bei `1.0` `b`, dazwischen ein Übergang.
Mit `smoothstep(0.3, 0.7, uv.y)` verschiebst und schärfst du den Übergang: unter 0,3 ist das Ergebnis 0, über 0,7 ist es 1.
""", VOID + '''    vec2 uv = fragCoord / iResolution.xy;
    vec3 himmel = vec3(0.10, 0.18, 0.40);
    vec3 abend = vec3(1.00, 0.55, 0.30);
    fragColor = vec4(himmel, 1.0);
}
''', "Mische beide Farben zu einem Abendhimmel: unten warm, oben dunkelblau.",
"vec3 farbe = mix(abend, himmel, uv.y); und farbe in fragColor einsetzen.", VOID + '''    vec2 uv = fragCoord / iResolution.xy;
    vec3 himmel = vec3(0.10, 0.18, 0.40);
    vec3 abend = vec3(1.00, 0.55, 0.30);
    vec3 farbe = mix(abend, himmel, smoothstep(0.0, 0.9, uv.y));
    fragColor = vec4(farbe, 1.0);
}
''', [("mix() mischt zwei Farben", lambda k: k.code(r"\bmix\s*\(")), ("Unten warm", lambda k: k.at(.5, .97)[0] > k.at(.5, .97)[2]), ("Oben blau", lambda k: k.at(.5, .03)[2] > k.at(.5, .03)[0])])

COURSE.lesson("kreis", "Eine Form aus Abstand", "length, smoothstep", """
Einen Kreis beschreibst du über den **Abstand**: Alles, was näher als der Radius an der Mitte liegt, gehört dazu.
```
vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
float d = length(p) - 0.3;
```
`p` hat den Nullpunkt in der Mitte, und Kreise bleiben auch im Querformat rund. `d` ist innen negativ, außen positiv. `smoothstep(0.0, 0.005, d)` macht daraus eine glatte Kante.
Solche Abstandsformeln heißen SDF. Inigo Quilez [sammelt sie für viele Formen](https://iquilezles.org/articles/distfunctions2d/).
""", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec3 papier = vec3(0.96, 0.94, 0.89);
    vec3 tinte = vec3(0.86, 0.22, 0.27);
    fragColor = vec4(papier, 1.0);
}
''', "Zeichne einen Kreis mit weicher Kante in die Mitte.",
"float d = length(p) - 0.3; vec3 farbe = mix(tinte, papier, smoothstep(0.0, 0.005, d));", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec3 papier = vec3(0.96, 0.94, 0.89);
    vec3 tinte = vec3(0.86, 0.22, 0.27);
    float d = length(p) - 0.3;
    fragColor = vec4(mix(tinte, papier, smoothstep(0.0, 0.005, d)), 1.0);
}
''', [("length() misst den Abstand", lambda k: k.code(r"\b(length|distance)\s*\(")), ("smoothstep() glättet die Kante", lambda k: k.code(r"\bsmoothstep\s*\(")),
     ("Die Mitte hebt sich vom Rand ab", lambda k: k._far(k.at(.5, .5), k.at(.03, .03)) > 40)])

COURSE.lesson("zeit", "Bewegung mit iTime", "iTime, sin", """
`iTime` zählt die Sekunden seit dem Start. Setzt du es in `sin(…)` ein, pendelt der Wert zwischen -1 und 1.
```
float puls = 0.3 + 0.1 * sin(iTime * 2.0);
```
Auch der Ort darf wandern: `p.x += 0.2 * sin(iTime);` verschiebt alles, was danach berechnet wird.
""", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float ring = abs(length(p) - 0.3);
    float glut = 0.01 / ring;
    fragColor = vec4(glut * vec3(0.3, 0.7, 1.0), 1.0);
}
''', "Lass den leuchtenden Ring atmen, also größer und kleiner werden.",
"Ersetz 0.3 im Ring durch 0.3 + 0.1 * sin(iTime * 2.0).", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float ring = abs(length(p) - 0.3 - 0.1 * sin(iTime * 2.0));
    float glut = 0.01 / ring;
    fragColor = vec4(glut * vec3(0.3, 0.7, 1.0), 1.0);
}
''', [("iTime kommt vor", lambda k: k.code(r"\biTime\b")), ("Das Bild bewegt sich", lambda k: k.moves())])

COURSE.lesson("raster", "Kacheln mit fract", "fract, floor", """
`fract(x)` behält nur den Teil nach dem Komma. Aus einem Bild werden so viele gleiche Kacheln:
```
vec2 g = p * 6.0;
vec2 zelle = floor(g);        // welche Kachel?
vec2 q = fract(g) - 0.5;      // wo in der Kachel?
```
Aus `zelle` machst du Unterschiede: `mod(zelle.x + zelle.y, 2.0)` ergibt abwechselnd 0 und 1 wie auf einem Schachbrett.
""", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float d = length(p) - 0.35;
    vec3 farbe = mix(vec3(0.95, 0.77, 0.25), vec3(0.11, 0.16, 0.28), smoothstep(0.0, 0.01, d));
    fragColor = vec4(farbe, 1.0);
}
''', "Wiederhole den Kreis in mindestens fünf mal fünf Kacheln und gib jeder zweiten Kachel eine andere Farbe oder Größe.",
"Miss d mit q statt p. Danach float w = mod(zelle.x + zelle.y, 2.0); und den Radius 0.2 + 0.2 * w.", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec2 g = p * 6.0;
    vec2 zelle = floor(g);
    vec2 q = fract(g) - 0.5;
    float w = mod(zelle.x + zelle.y, 2.0);
    float d = length(q) - (0.18 + 0.24 * w);
    vec3 farbe = mix(vec3(0.95, 0.77 - 0.4 * w, 0.25), vec3(0.11, 0.16, 0.28), smoothstep(0.0, 0.02, d));
    fragColor = vec4(farbe, 1.0);
}
''', [("fract() oder mod() wiederholt", lambda k: k.code(r"\b(fract|mod)\s*\(")), ("floor() kennt die Kachel", lambda k: k.code(r"\bfloor\s*\(")),
     ("Das Muster füllt das Bild", lambda k: sum(k._far(k.a[1][x], k.a[1][x + 1]) > 12 for x in range(k.n - 1)) >= 3)])

COURSE.lesson("regler", "Eigene Regler", "uniform", """
Ein `uniform` ist ein Wert, den der Shader von außen bekommt. Er steht ganz oben, vor der Funktion:
```
uniform float zoom;
```
plotart legt dafür einen Regler an. Mit einer Notiz bestimmst du Startwert und Grenzen: `uniform float zoom; // 6 1 20` heißt Start bei 6, von 1 bis 20.
Polarkoordinaten passen gut dazu: `atan(p.y, p.x)` ist der Winkel, `length(p)` der Radius.
""", VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float w = atan(p.y, p.x);
    float r = length(p);
    float strahlen = sin(w * 8.0);
    fragColor = vec4(vec3(smoothstep(-0.05, 0.05, strahlen)), 1.0);
}
''', "Dreh die Strahlen zu einer Spirale und mach die Drehung und die Anzahl einstellbar.",
"uniform float arme; // 8 1 30 und uniform float drall; // 20 0 60, dann sin(w * floor(arme) + r * drall)", "uniform float arme; // 8 1 30\nuniform float drall; // 20 0 60\n\n" + VOID + '''    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float w = atan(p.y, p.x);
    float r = length(p);
    float strahlen = sin(w * floor(arme) + r * drall - iTime);
    vec3 farbe = mix(vec3(0.95, 0.93, 0.88), vec3(0.75, 0.15, 0.20), smoothstep(-0.05, 0.05, strahlen));
    fragColor = vec4(farbe, 1.0);
}
''', [("Zwei eigene uniform-Werte", lambda k: k.count(r"(?m)^\s*uniform\s+(float|int)\s+\w+") >= 2), ("Der Radius dreht den Winkel weiter", lambda k: k.code(r"\bsin\s*\([^;]*\b(r|radius|length)\b"))])

COURSE.lesson("noise", "Noise selbst gebaut", "hash, eigene Funktionen", """
GLSL hat kein fertiges Noise. Du baust es aus zwei Funktionen: `hash` liefert für jede Ecke eines Rasters eine feste Zufallszahl, `noise` überblendet weich zwischen den vier Ecken.
Legst du mehrere Lagen übereinander, jede doppelt so fein und halb so stark, entsteht **fBm**: Wolken, Rauch, Gebirge. Die Funktionen stehen schon da, dir fehlt die Schleife.
""", '''
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = fragCoord / iResolution.y * 4.0;
    float n = noise(p);
    fragColor = vec4(vec3(n), 1.0);
}
''', "Schreib eine Funktion fbm mit einer Schleife über fünf Lagen und färbe die Wolken ein.",
"float s = 0.0, a = 0.5; for (int i = 0; i < 5; i++) { s += a * noise(p); p *= 2.0; a *= 0.5; } return s;", '''
float hash(vec2 p) {
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) {
        s += a * noise(p);
        p = p * 2.0 + 13.7;
        a *= 0.5;
    }
    return s;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = fragCoord / iResolution.y * 4.0;
    float n = fbm(p + iTime * 0.1);
    vec3 farbe = mix(vec3(0.12, 0.28, 0.55), vec3(1.0, 0.97, 0.92), smoothstep(0.3, 0.7, n));
    fragColor = vec4(farbe, 1.0);
}
''', [("Eine Schleife über mehrere Lagen", lambda k: k.code(r"\bfor\s*\(")), ("Mindestens drei eigene Funktionen", lambda k: k.count(r"(?m)^\s*(float|vec[234])\s+\w+\s*\([^;]*\)\s*\{") >= 3), ("Farbe statt Grau", lambda k: k.coloured())])

COURSE.lesson("verzerren", "Verzerrter Raum", "Domain Warping", """
Fütterst du Noise mit Noise, beginnt das Bild zu fließen: Der Ort wird verschoben, bevor er gemessen wird.
```
vec2 q = vec2(fbm(p), fbm(p + 5.2));
float n = fbm(p + 3.0 * q);
```
Die Technik heißt **Domain Warping**. Eine Erklärung mit vielen Bildern gibt es bei [Inigo Quilez](https://iquilezles.org/articles/warp/).
""", '''
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.0 + 13.7; a *= 0.5; }
    return s;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = fragCoord / iResolution.y * 3.0;
    float n = fbm(p);
    fragColor = vec4(mix(vec3(0.05, 0.10, 0.18), vec3(0.95, 0.75, 0.45), n), 1.0);
}
''', "Verschiebe den Ort mit zwei fbm-Werten, bevor du misst, und lass alles langsam fließen.",
"vec2 q = vec2(fbm(p + iTime * 0.1), fbm(p + 5.2)); float n = fbm(p + 3.0 * q);", '''
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }

float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x),
               mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

float fbm(vec2 p) {
    float s = 0.0, a = 0.5;
    for (int i = 0; i < 5; i++) { s += a * noise(p); p = p * 2.0 + 13.7; a *= 0.5; }
    return s;
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = fragCoord / iResolution.y * 3.0;
    vec2 q = vec2(fbm(p + iTime * 0.15), fbm(p + 5.2 - iTime * 0.1));
    float n = fbm(p + 3.0 * q);
    vec3 farbe = mix(vec3(0.05, 0.10, 0.18), vec3(0.95, 0.75, 0.45), smoothstep(0.2, 0.8, n));
    farbe = mix(farbe, vec3(0.75, 0.20, 0.25), q.x * q.x);
    fragColor = vec4(farbe, 1.0);
}
''', [("fbm wird mehrmals verwendet", lambda k: k.count(r"\bfbm\s*\(") >= 4), ("Das Bild fließt", lambda k: k.moves()), ("Farbe statt Grau", lambda k: k.coloured())])

COURSE.lesson("raymarching", "3D ohne Dreiecke", "Raymarching", """
Von jedem Bildpunkt geht ein Strahl in den Raum. Eine Funktion `szene(p)` sagt, wie weit die nächste Fläche entfernt ist. So weit darfst du gefahrlos weitergehen. Nach einigen Schritten bist du dort oder im Leeren.
Den Körper beschreibst du wieder mit Abständen: `min(a, b)` vereint zwei Formen. Mit `mod` wiederholst du den ganzen Raum.
Das Licht kommt aus der Richtung der Fläche, der **Normale**: Sie zeigt, wohin der Abstand am schnellsten wächst.
""", '''
float szene(vec3 p) {
    return length(p) - 1.0;                          // eine Kugel
}

vec3 normale(vec3 p) {
    vec2 e = vec2(0.001, 0.0);
    return normalize(vec3(szene(p + e.xyy) - szene(p - e.xyy),
                          szene(p + e.yxy) - szene(p - e.yxy),
                          szene(p + e.yyx) - szene(p - e.yyx)));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec3 auge = vec3(0.0, 0.0, -3.0), strahl = normalize(vec3(uv, 1.2));
    float t = 0.0;
    for (int i = 0; i < 90; i++) {
        float d = szene(auge + strahl * t);
        if (d < 0.001 || t > 20.0) break;
        t += d;
    }
    vec3 farbe = vec3(0.06, 0.08, 0.12);
    if (t < 20.0) {
        vec3 n = normale(auge + strahl * t);
        farbe = vec3(0.95, 0.55, 0.30) * (0.2 + 0.8 * max(0.0, dot(n, normalize(vec3(0.6, 0.8, -0.6)))));
    }
    fragColor = vec4(farbe, 1.0);
}
''', "Ergänze einen zweiten Körper, zum Beispiel einen Torus oder einen Boden, und bring Bewegung hinein.",
"float torus = length(vec2(length(p.xz) - 1.6, p.y)) - 0.15; return min(length(p) - 1.0, torus); Für die Bewegung p vorher mit cos und sin von iTime drehen.", '''
float szene(vec3 p) {
    float c = cos(iTime * 0.6 + 0.5), s = sin(iTime * 0.6 + 0.5);
    p.yz = mat2(c, -s, s, c) * p.yz;
    float torus = length(vec2(length(p.xz) - 1.3, p.y)) - 0.12;
    return min(length(p) - 0.8 - 0.05 * sin(8.0 * p.x) * sin(8.0 * p.y) * sin(8.0 * p.z), torus);
}

vec3 normale(vec3 p) {
    vec2 e = vec2(0.001, 0.0);
    return normalize(vec3(szene(p + e.xyy) - szene(p - e.xyy),
                          szene(p + e.yxy) - szene(p - e.yxy),
                          szene(p + e.yyx) - szene(p - e.yyx)));
}

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    vec3 auge = vec3(0.0, 0.0, -3.5), strahl = normalize(vec3(uv, 1.2));
    float t = 0.0;
    for (int i = 0; i < 90; i++) {
        float d = szene(auge + strahl * t);
        if (d < 0.001 || t > 20.0) break;
        t += d * 0.8;
    }
    vec3 farbe = vec3(0.06, 0.08, 0.12);
    if (t < 20.0) {
        vec3 n = normale(auge + strahl * t);
        farbe = vec3(0.95, 0.55, 0.30) * (0.2 + 0.8 * max(0.0, dot(n, normalize(vec3(0.6, 0.8, -0.6)))));
    }
    fragColor = vec4(farbe, 1.0);
}
''', [("Zwei Körper in szene()", lambda k: k.code(r"\bmin\s*\(")), ("Die Szene bewegt sich", lambda k: k.moves())])
