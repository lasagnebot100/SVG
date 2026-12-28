"""GLSL-Texte der Shader-Bausteine (Schreibweise wie auf shadertoy.com).

Muster bekommen groesse, form, zeit (0 … 2π je Durchlauf, dadurch nahtlos) und drei Farben,
Effekte lesen das bisher Gezeichnete aus iChannel0 und bekommen staerke, groesse und zeit.
"""
_NOISE = """
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
    vec2 i = floor(p), f = fract(p);
    f = f * f * (3.0 - 2.0 * f);
    return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + 1.0), f.x), f.y);
}
"""
_FBM = _NOISE + """float fbm(vec2 p) {
    float v = 0.0, a = 0.5;
    for (int i = 0; i < 6; i++) { v += a * noise(p); p = mat2(1.6, 1.2, -1.2, 1.6) * p; a *= 0.5; }
    return v;
}
"""
_PATTERN = """uniform float groesse;
uniform float form;
uniform float zeit;
uniform vec3 farbe_a;
uniform vec3 farbe_b;
uniform vec3 farbe_c;
%s
vec3 verlauf(float v) {
    v = clamp(v, 0.0, 1.0);
    return v < 0.5 ? mix(farbe_a, farbe_b, v * 2.0) : mix(farbe_b, farbe_c, v * 2.0 - 1.0);
}
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y * 4.0 / max(groesse, 0.01);
%s
}
"""
PATTERNS = {
    "plasma": ("Plasma", "", """    float v = 0.0;
    for (int i = 1; i <= 4; i++) {                    // überlagerte Sinusfelder
        float fi = float(i);
        p += form * 0.5 * vec2(sin(p.y * fi + zeit), cos(p.x * fi - zeit)) / fi;
        v += sin(length(p) * 3.0 * fi - zeit * fi) / fi;
    }
    fragColor = vec4(verlauf(0.5 + 0.5 * sin(v * 2.0)), 1.0);"""),
    "wolken": ("Wolken", _FBM, """    vec2 weg = vec2(cos(zeit), sin(zeit)) * 0.6;
    vec2 q = vec2(fbm(p + weg), fbm(p + vec2(5.2, 1.3) - weg));
    float v = fbm(p + form * 3.0 * q);                // Rauschen, das sich selbst verbiegt
    fragColor = vec4(verlauf(smoothstep(0.15, 0.85, v)), 1.0);"""),
    "zellen": ("Zellen", _NOISE, """    p *= 1.5;
    float nah = 9.0, zweit = 9.0;
    vec2 i = floor(p), f = fract(p);
    for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) {
        vec2 n = vec2(float(x), float(y));
        vec2 z = vec2(hash(i + n), hash(i + n + 17.7));
        float d = length(n + 0.5 + 0.45 * form * 2.0 * sin(zeit + 6.2831 * z) - f);
        if (d < nah) { zweit = nah; nah = d; } else if (d < zweit) zweit = d;
    }
    fragColor = vec4(mix(farbe_a, verlauf(0.4 + 0.6 * nah), smoothstep(0.02, 0.1, zweit - nah)), 1.0);"""),
    "ringe": ("Interferenz", "", """    float v = 0.0;
    for (int i = 0; i < 5; i++) {                     // Wellen aus fünf Quellen
        float w = 6.2831 * float(i) / 5.0;
        v += sin(length(p - (0.4 + form) * vec2(cos(w), sin(w))) * 12.0 - zeit);
    }
    fragColor = vec4(verlauf(0.5 + 0.2 * v), 1.0);"""),
    "tunnel": ("Tunnel", "", """    float r = length(p), w = atan(p.y, p.x);
    float v = sin(6.0 / max(r, 0.02) + zeit) * cos(w * floor(2.0 + form * 12.0));
    vec3 col = verlauf(0.5 + 0.5 * v);
    fragColor = vec4(mix(farbe_a, col, smoothstep(0.0, 0.7, r)), 1.0);"""),
    "tropfen": ("Kugeln aus Licht", "", """    float v = 0.0;
    for (int i = 0; i < 7; i++) {                     // weiche Kugeln, die verschmelzen
        float fi = float(i);
        vec2 m = (0.4 + form) * vec2(cos(zeit + fi * 2.4), sin(zeit * (mod(fi, 2.0) < 0.5 ? 1.0 : 2.0) + fi * 1.7));
        v += 0.09 / max(dot(p - m, p - m), 0.001);
    }
    fragColor = vec4(verlauf(smoothstep(0.3, 2.2, v)), 1.0);"""),
}
_EFFECT = """uniform float staerke;
uniform float groesse;
uniform float zeit;
%s
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    vec2 seite = vec2(iResolution.x / iResolution.y, 1.0);      // gleicht das Seitenverhältnis aus
%s
}
"""
EFFECTS = {
    "fehldruck": ("Fehldruck", _NOISE, """    vec2 d = staerke * 0.02 * groesse * vec2(cos(zeit), 0.4 + sin(zeit));
    vec3 col = vec3(texture(iChannel0, uv + d).r, texture(iChannel0, uv).g, texture(iChannel0, uv - d).b);
    fragColor = vec4(col + (hash(fragCoord) - 0.5) * 0.12 * staerke, 1.0);"""),
    "gluehen": ("Glühen", "", """    vec3 col = texture(iChannel0, uv).rgb, licht = vec3(0.0);
    for (int i = 0; i < 48; i++) {                    // helle Stellen ringsum einsammeln
        float r = sqrt((float(i) + 0.5) / 48.0), w = float(i) * 2.39996;
        vec3 c = texture(iChannel0, uv + 0.06 * groesse * r * vec2(cos(w), sin(w)) / seite).rgb;
        licht += c * smoothstep(0.2, 0.9, max(c.r, max(c.g, c.b))) * (1.0 - r);
    }
    fragColor = vec4(1.0 - (1.0 - col) * exp(-licht / 8.0 * staerke), 1.0);"""),
    "wasser": ("Wasser", "", """    vec2 p = uv * 12.0 / groesse;
    vec2 d = vec2(sin(p.y * 1.7 + zeit) + sin(p.x + p.y - zeit), cos(p.x * 1.4 - zeit) + cos(p.y - p.x + zeit));
    fragColor = vec4(texture(iChannel0, uv + d * 0.02 * staerke).rgb, 1.0);"""),
    "kaleidoskop": ("Kaleidoskop", "", """    vec2 p = (uv - 0.5) * seite;
    float n = max(2.0, floor(2.0 + staerke * 10.0)), keil = 6.2831853 / n;
    float w = mod(atan(p.y, p.x) + zeit, keil);
    w = abs(w - 0.5 * keil);
    fragColor = vec4(texture(iChannel0, 0.5 + length(p) / groesse * vec2(cos(w), sin(w)) / seite).rgb, 1.0);"""),
    "wirbel": ("Strudel", "", """    vec2 p = (uv - 0.5) * seite;
    float w = staerke * 6.0 * exp(-dot(p, p) * 12.0 / (groesse * groesse)) * cos(zeit);
    p = mat2(cos(w), -sin(w), sin(w), cos(w)) * p;
    fragColor = vec4(texture(iChannel0, 0.5 + p / seite).rgb, 1.0);"""),
    "bildschirm": ("Röhrenfernseher", "", """    vec2 p = uv * 2.0 - 1.0;
    p *= 1.0 + 0.12 * staerke * dot(p.yx, p.yx);      // gewölbte Scheibe
    vec2 q = p * 0.5 + 0.5;
    vec3 col = texture(iChannel0, q).rgb;
    col *= 1.0 - 0.45 * staerke * (0.5 + 0.5 * sin(q.y * 700.0 / groesse + zeit));
    col *= smoothstep(1.02, 0.98, max(abs(p.x), abs(p.y))) * (1.0 - 0.3 * staerke * dot(p, p));
    fragColor = vec4(col * (1.0 + 0.25 * staerke), 1.0);"""),
    "halbton": ("Druckraster", "", """    vec2 p = fragCoord / iResolution.y * 90.0 / groesse;
    p = mat2(0.7071, -0.7071, 0.7071, 0.7071) * p;    // um 45° gedrehtes Raster
    vec2 z = mat2(0.7071, 0.7071, -0.7071, 0.7071) * (floor(p) + 0.5) * groesse / 90.0 / seite;
    vec3 col = texture(iChannel0, z).rgb;
    float dunkel = 1.0 - dot(col, vec3(0.3, 0.59, 0.11));
    float punkt = smoothstep(0.05, -0.05, length(fract(p) - 0.5) - 0.72 * sqrt(dunkel));
    fragColor = vec4(mix(texture(iChannel0, uv).rgb, mix(vec3(1.0), col * 0.8, punkt), staerke), 1.0);"""),
    "vignette": ("Vignette & Körnung", _NOISE, """    vec3 col = texture(iChannel0, uv).rgb;
    col *= mix(1.0, smoothstep(0.95 * groesse, 0.3 * groesse, length(uv - 0.5)), staerke);
    fragColor = vec4(col + (hash(fragCoord + floor(zeit * 40.0)) - 0.5) * 0.15 * staerke, 1.0);"""),
}
TRAIL = """uniform float bleiben;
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
"""
OWN = """uniform float a;            // die Eingänge a, b, c, d
uniform vec3 farbe1;

void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 p = (fragCoord - 0.5 * iResolution.xy) / iResolution.y;
    float v = 0.5 + 0.5 * sin(length(p) * 40.0 - iTime * 3.0 + a);
    fragColor = vec4(farbe1 * v, 1.0);
}"""


def pattern(key: str) -> str:
    _, helpers, body = PATTERNS[key]
    return _PATTERN % (helpers.strip("\n"), body)


def effect(key: str) -> str:
    _, helpers, body = EFFECTS[key]
    return _EFFECT % (helpers.strip("\n"), body)
