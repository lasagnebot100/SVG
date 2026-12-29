// openFrameworks: Staubkugel aus 40 000 Punkten
// Die Punkte liegen in einem ofMesh und gehen in einem Zug an die Grafikkarte. ofEasyCam sorgt für den räumlichen Blick.
class ofApp : public ofBaseApp {
public:
	ofMesh punkte;
	vector<glm::vec3> richtung;
	ofEasyCam kamera;
	float rauheit;

	void setup() {
		ofSetWindowShape(900, 900);
		ofBackground(14, 16, 26);
		int anzahl = plotart::param("Punkte", 40000, 1000, 200000);
		rauheit = plotart::param("Rauheit", 1.0, 0.0, 3.0);
		punkte.setMode(OF_PRIMITIVE_POINTS);
		for (int i = 0; i < anzahl; i++) {
			float z = ofRandom(-1, 1), w = ofRandom(TWO_PI), r = sqrt(1 - z * z);
			richtung.push_back(glm::vec3(r * cos(w), z, r * sin(w)));
			punkte.addVertex(richtung.back());
			punkte.addColor(ofColor::white);
		}
		kamera.setDistance(900);
	}

	void update() {
		float t = ofGetElapsedTimef() * 0.25;
		for (size_t i = 0; i < richtung.size(); i++) {
			auto d = richtung[i];
			float n = ofSignedNoise(d.x * 1.6 + t, d.y * 1.6, d.z * 1.6, plotart::seed());
			punkte.setVertex(i, d * (260 + 120 * rauheit * n));
			punkte.setColor(i, ofColor(80, 140, 255).getLerped(ofColor(255, 190, 90), ofClamp(n + 0.5, 0, 1)));
		}
	}

	void draw() {
		kamera.begin();
		ofRotateYDeg(ofGetElapsedTimef() * 12);
		ofEnableBlendMode(OF_BLENDMODE_ADD);
		glPointSize(1.6);
		punkte.draw();
		kamera.end();
	}
};
