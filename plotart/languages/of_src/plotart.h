// plotart: sliders, seed and pictures for openFrameworks sketches in the Studio.
#pragma once
#include "ofMain.h"
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdlib>
#include <fstream>
#include <map>
#include <sstream>
#include <string>
#include <vector>

namespace plotart {

inline std::string env(const char* name, const std::string& fallback = "") {
	const char* v = std::getenv(name);
	return v ? v : fallback;
}

inline int seed() { return std::atoi(env("PLOTART_SEED", "1").c_str()); }

/// Only one picture instead of an animation (call it in setup()).
inline bool& single() { static bool on = false; return on; }
inline void still() { single() = true; }

// ---- sliders: values.tsv comes from the Studio, params.tsv tells it which sliders there are
struct Params {
	std::map<std::string, std::string> values;
	std::vector<std::string> names, lines;
	Params() {
		std::ifstream in(env("PLOTART_VALUES"));
		std::string line;
		while (std::getline(in, line)) {
			if (!line.empty() && line.back() == '\r') line.pop_back();
			auto tab = line.find('\t');
			if (tab != std::string::npos) values[line.substr(0, tab)] = line.substr(tab + 1);
		}
	}
	const std::string* get(const std::string& name, const std::string& kind, const std::string& def, const std::string& lo = "",
	                       const std::string& hi = "", const std::string& options = "") {
		if (std::find(names.begin(), names.end(), name) == names.end()) {
			names.push_back(name);
			std::ofstream out(env("PLOTART_PARAMS"), std::ios::app | std::ios::binary);
			out << name << '\t' << kind << '\t' << def << '\t' << lo << '\t' << hi << "\t\t" << options << '\n';
		}
		auto it = values.find(name);
		return it == values.end() ? nullptr : &it->second;
	}
};
inline Params& params() { static Params p; return p; }

inline std::string number(double v) { std::ostringstream s; s.imbue(std::locale::classic()); s << v; return s.str(); }
inline double number(const std::string& t) { std::istringstream s(t); s.imbue(std::locale::classic()); double v = 0; s >> v; return v; }

inline int param(const std::string& name, int def, int lo = 0, int hi = 0) {
	if (hi <= lo) hi = std::max(10, def * 3);
	auto v = params().get(name, "int", number(def), number(lo), number(hi));
	return v ? int(std::lround(number(*v))) : def;
}
inline float param(const std::string& name, double def, double lo = 0, double hi = 0) {
	if (hi <= lo) hi = std::max(1.0, def * 3);
	auto v = params().get(name, "float", number(def), number(lo), number(hi));
	return v ? float(number(*v)) : float(def);
}
inline bool param(const std::string& name, bool def) {
	auto v = params().get(name, "bool", def ? "TRUE" : "FALSE");
	return v ? *v == "true" : def;
}
/// "#rrggbb" gives a colour slider; other texts a text field
inline std::string param(const std::string& name, const char* def) {
	auto v = params().get(name, def[0] == '#' ? "color" : "text", def);
	return v ? *v : std::string(def);
}
inline ofColor color(const std::string& name, const std::string& def) {
	std::string hex = param(name, def.c_str());
	return ofColor::fromHex(int(std::strtol(hex.c_str() + (hex[0] == '#' ? 1 : 0), nullptr, 16)));
}
inline std::string choice(const std::string& name, const std::vector<std::string>& options) {
	std::string all;
	for (auto& o : options) all += (all.empty() ? "" : "\x1f") + o;
	auto v = params().get(name, "choice", options.at(0), "", "", all);
	return v ? *v : options.at(0);
}

// ---- time: counted in pictures (30 per second), so that every run gives the same animation
inline uint64_t& zeroFrame() { static uint64_t n = 0; return n; }
inline double seconds() { return double(ofGetFrameNum() - zeroFrame()) / 30.0; }
inline float elapsedf() { return float(seconds()); }
inline uint64_t elapsedMillis() { return uint64_t(seconds() * 1000.0); }
inline uint64_t elapsedMicros() { return uint64_t(seconds() * 1000000.0); }
inline double lastFrame() { return 1.0 / 30.0; }
inline void resetElapsed() { zeroFrame() = ofGetFrameNum(); }

// ---- pictures: draw() goes into an off-screen image, so hidden and small windows do no harm
class Recorder {
public:
	Recorder() {
		frames = std::max(1, std::atoi(env("PLOTART_FRAMES", "120").c_str()));
		limit = std::atof(env("PLOTART_LIMIT", "60").c_str());
		ofAddListener(ofEvents().draw, this, &Recorder::before, OF_EVENT_ORDER_BEFORE_APP);
		ofAddListener(ofEvents().draw, this, &Recorder::after, OF_EVENT_ORDER_AFTER_APP);
		start = std::chrono::steady_clock::now();
	}
	void before(ofEventArgs&) {
		int w = ofGetWidth(), h = ofGetHeight();
		bool fresh = !image.isAllocated() || image.getWidth() != w || image.getHeight() != h;
		if (fresh) {
			ofFboSettings s;
			s.width = w; s.height = h; s.internalformat = GL_RGBA;
			s.useDepth = true; s.numSamples = std::min(4, ofFbo::maxSamples());
			image.allocate(s);
		}
		image.begin();
		if (fresh || ofGetBackgroundAuto()) ofClear(ofGetBackgroundColor());
	}
	void after(ofEventArgs&) {
		image.end();
		ofPixels pixels;
		image.readToPixels(pixels);
		pixels.setImageType(OF_IMAGE_COLOR);
		char name[32];
		std::snprintf(name, sizeof(name), "/bild-%04d.png", ++count);
		ofSaveImage(pixels, env("PLOTART_OUT") + name);
		double seconds = std::chrono::duration<double>(std::chrono::steady_clock::now() - start).count();
		if (single() || count >= frames || seconds > limit) ofExit(0);
	}
private:
	ofFbo image;
	int count = 0, frames;
	double limit;
	std::chrono::steady_clock::time_point start;
};

} // namespace plotart

#define ofGetElapsedTimef plotart::elapsedf
#define ofGetElapsedTimeMillis plotart::elapsedMillis
#define ofGetElapsedTimeMicros plotart::elapsedMicros
#define ofGetLastFrameTime plotart::lastFrame
#define ofResetElapsedTimeCounter plotart::resetElapsed
