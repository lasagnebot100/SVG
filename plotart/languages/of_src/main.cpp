// Written by plotart: the sketch, and the program around it. Changes here are lost at the next run.
#include "plotart.h"
#define main plotart_user_main
#include "skizze.cpp.inc"
#undef main

int main() {
	ofGLFWWindowSettings settings;
	settings.setGLVersion(__GL_MAJOR__, __GL_MINOR__);
	settings.setSize(__WIDTH__, __HEIGHT__);
	settings.visible = false;
	settings.resizable = false;
	auto window = ofCreateWindow(settings);
	ofSetVerticalSync(false);
	ofSetFrameRate(0);
	ofSetEscapeQuitsApp(false);
	ofSeedRandom(plotart::seed());
	plotart::Recorder recorder;
	ofRunApp(window, std::make_shared<ofApp>());
	return ofRunMainLoop();
}
