PYTHON ?= python3
GRADLE ?= ./gradlew
DIST ?= build/dist
PROFILE ?= core
CAPTURE_DIR ?= build/measurements/$(PROFILE)
EVIDENCE ?= build/evidence
SOAK_SECONDS ?= 7200
VERSION := $(shell sed -n 's/^mod_version=//p' gradle.properties)

.PHONY: bootstrap doctor build test demo bench acceptance verify docs release verify-shaders demo-world capture frame-report soak

bootstrap:
	$(GRADLE) --console=plain -PwithIris downloadAssets

doctor:
	$(PYTHON) tools/doctor.py

build:
	$(GRADLE) --console=plain build
	$(PYTHON) tools/shaders.py --pack "$(DIST)/Worldlight-Shader.zip"
	$(PYTHON) tools/geometry.py "$(DIST)/Worldlight-Relief.zip"
	$(PYTHON) tools/demo_pack.py "$(DIST)/Worldlight-Demo.zip"
	cp "build/libs/worldlight-$(VERSION).jar" "$(DIST)/worldlight-client.jar"

test: verify-shaders
	$(PYTHON) -m unittest discover -s tests -v

verify-shaders:
	$(PYTHON) tools/shaders.py

demo-world:
	$(PYTHON) tools/demo_pack.py "$(DIST)/Worldlight-Demo.zip"

demo:
	$(PYTHON) tools/demo.py "$(PROFILE)"

capture:
	$(PYTHON) tools/capture.py "$(PROFILE)" "$(CAPTURE_DIR)"

bench:
	$(PYTHON) tools/capture.py baseline "$(EVIDENCE)/baseline"
	$(PYTHON) tools/capture.py core "$(EVIDENCE)/core"
	$(PYTHON) tools/evidence.py seal "$(EVIDENCE)"
	$(PYTHON) tools/evidence.py verify "$(EVIDENCE)"

soak:
	$(PYTHON) tools/capture.py "$(PROFILE)" "$(CAPTURE_DIR)" --soak-seconds "$(SOAK_SECONDS)"

frame-report: verify
	$(PYTHON) tools/evidence.py report "$(EVIDENCE)"

acceptance: test bench
	$(PYTHON) tools/evidence.py negative "$(EVIDENCE)"

verify:
	$(PYTHON) tools/evidence.py verify "$(EVIDENCE)"

docs:
	$(PYTHON) tools/render_diagrams.py

release:
	test -n "$(TAG)"
	gh workflow run release.yml --ref "$(TAG)" -f tag="$(TAG)"
