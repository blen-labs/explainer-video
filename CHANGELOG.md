# Changelog

## [0.6.1](https://github.com/blen-labs/explainer-video/compare/v0.6.0...v0.6.1) (2026-12-23)


### Documentation

* correct what the README says about page films, tests and releases ([#32](https://github.com/blen-labs/explainer-video/issues/32)) ([56058a4](https://github.com/blen-labs/explainer-video/commit/56058a4269a597c82ff85068898982161429ed1c))

## [0.6.0](https://github.com/blen-labs/explainer-video/compare/v0.5.0...v0.6.0) (2026-12-23)


### Features

* a film engine that draws each film from its own code ([#27](https://github.com/blen-labs/explainer-video/issues/27)) ([0e1e272](https://github.com/blen-labs/explainer-video/commit/0e1e272c6db458f5e65b49e6b144207990843b87))
* direct any kind of video from one line ([#28](https://github.com/blen-labs/explainer-video/issues/28)) ([c541250](https://github.com/blen-labs/explainer-video/commit/c5412501b18c81cd1f6b4b5b64865dddb30f47e2))


### Fixes

* close the gaps in the film lock and its checks ([#30](https://github.com/blen-labs/explainer-video/issues/30)) ([0b3d466](https://github.com/blen-labs/explainer-video/commit/0b3d466c7894880f8ae7f952ba453645da500e09))
* **deps:** bump @takumi-rs/core from 2.22.1 to 2.23.2 ([#26](https://github.com/blen-labs/explainer-video/issues/26)) ([dc764a8](https://github.com/blen-labs/explainer-video/commit/dc764a838ee3de2556b25ceedcbf0618c8563991))

## [0.5.0](https://github.com/blen-labs/explainer-video/compare/v0.4.0...v0.5.0) (2026-12-03)


### Features

* contact sheets of the stills; mux.sh fixes ([#12](https://github.com/blen-labs/explainer-video/issues/12)) ([227a5ed](https://github.com/blen-labs/explainer-video/commit/227a5ed1ac5cc83542e1c523146a5a60e71c6327))
* ElevenLabs voice engine, with Kokoro as the local fallback ([#8](https://github.com/blen-labs/explainer-video/issues/8)) ([b66877b](https://github.com/blen-labs/explainer-video/commit/b66877b88d941fc05a8cf66886fa6b013961302f))
* render the video in 4K by default, with QUALITY=draft for a quick 1080p look ([#18](https://github.com/blen-labs/explainer-video/issues/18)) ([8a070c3](https://github.com/blen-labs/explainer-video/commit/8a070c3f52c514c58650f00fc234e8eb3c0e3d95))
* shorter scene pauses for the local voice, and music the user chooses ([#20](https://github.com/blen-labs/explainer-video/issues/20)) ([b571cb5](https://github.com/blen-labs/explainer-video/commit/b571cb5ed97b160076d8f11c4d701433bf90b2c1))
* two short question rounds, only for what the request leaves open ([#21](https://github.com/blen-labs/explainer-video/issues/21)) ([e174955](https://github.com/blen-labs/explainer-video/commit/e174955e94b5be1b6085364fab12222517d0c7ba))


### Fixes

* style tags with attributes, font-face errors, close-up motion blur, CI on main ([#16](https://github.com/blen-labs/explainer-video/issues/16)) ([842a846](https://github.com/blen-labs/explainer-video/commit/842a846182a9efb8e220384c33b1af593e51eef1))
* tts_elevenlabs.py stops on all-caps words until each is decided ([#22](https://github.com/blen-labs/explainer-video/issues/22)) ([8d5fd3f](https://github.com/blen-labs/explainer-video/commit/8d5fd3fa9944651f226cb10b200f6da6e57b411b))
* typed and wiped lines keep their descenders; check.mjs reports cut glyphs and soft images ([#17](https://github.com/blen-labs/explainer-video/issues/17)) ([ef36610](https://github.com/blen-labs/explainer-video/commit/ef3661019ffabeeeb97ee33a5ac6cfbab8c1e53f))


### Documentation

* call the studio style a product video, not a product film ([#19](https://github.com/blen-labs/explainer-video/issues/19)) ([e7da827](https://github.com/blen-labs/explainer-video/commit/e7da8275a3e2c5c99498a7daa3503ac8cd387c1e))

## [0.4.0](https://github.com/blen-labs/explainer-video/releases/tag/v0.4.0) (2026-12-03)

### Features

* A renderer that needs no browser (Takumi, about 8 MB)
* Three styles: studio (product films), paper (documents and numbers) and system (systems and code); the launch, blueprint, newsroom, code and slides styles are removed
* A music bed for each style, and sounds at each action
* A check for the generated look, and a check that flags text under 24 px on screen
* The theme logo shows on the chapter cards and the end card

Earlier versions are in the git history.
