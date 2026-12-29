// openFrameworks: Wellenfeld aus Linien
// plotart::param() und plotart::color() erzeugen Regler. Der Seed verschiebt das Rauschen: neuer Seed, neues Bild.
class ofApp : public ofBaseApp {
public:
	int linien;
	float hoehe;
	ofColor farbe;

	void setup() {
		ofSetWindowShape(900, 900);
		ofBackground(246, 243, 236);
		linien = plotart::param("Linien", 70, 10, 200);
		hoehe = plotart::param("Wellenhöhe", 130.0, 0.0, 300.0);
		farbe = plotart::color("Farbe", "#1f5fbf");
	}

	void draw() {
		float t = ofGetElapsedTimef() * 0.5;
		ofNoFill();
		ofSetLineWidth(1.5);
		for (int i = 0; i < linien; i++) {
			ofPolyline linie;
			for (int x = 70; x <= 830; x += 6) {
				float rand = sin(ofMap(x, 70, 830, 0, PI));          // außen ruhig, in der Mitte bewegt
				float n = ofNoise(x * 0.005, i * 0.06, t, plotart::seed() * 7.3) - 0.5;
				linie.addVertex(x, ofMap(i, 0, linien - 1, 130, 770) + hoehe * rand * n);
			}
			ofSetColor(farbe.getLerped(ofColor(228, 87, 46), float(i) / linien), 190);
			linie.draw();
		}
	}
};
