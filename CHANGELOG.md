# Changelog

## [0.6.1](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.6.0...v0.6.1) (2027-01-02)


### Bug Fixes

* require tap 0.10.0 ([87b91bf](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/87b91bf6c6d87e0294140504597b7b70d9f9beee))
* require tap 0.10.0 ([7e27c05](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/7e27c05fad13e2fa897986ffd0654b0dbb5ff39a))

## [0.6.0](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.9...v0.6.0) (2026-12-31)


### ⚠ BREAKING CHANGES

* requires tap >=0.10.0-rc.1 and compliance_core >=0.10.0; a grid made by an earlier tap cannot be booted.

### Bug Fixes

* run on tap 0.10 ([a8ddd79](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/a8ddd796a6fc07af7e098b28d0b05e9917d8ca6a))

## [0.5.9](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.8...v0.5.9) (2026-12-08)


### Bug Fixes

* raise the tap floor to v0.7.1 with compliance-core 0.9.3 (tap[#1760](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/issues/1760)) ([061882a](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/061882a810f37b42b93cc62d2793130811da27ec))
* raise the tap floor to v0.7.1 with compliance-core 0.9.3 (tap[#1760](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/issues/1760)) ([66f537e](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/66f537e28dee3b7c238009f727401cce46679f18))

## [0.5.8](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.7...v0.5.8) (2026-12-06)


### Bug Fixes

* **grift:** seeded CARES nodes inherit their dimension from core ([f87d67f](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/f87d67fadfb5bc7b7ca4c1d6e2a378399f1869f3))
* **grift:** seeded CARES nodes inherit their dimension from core ([66bc741](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/66bc7411b8563bd2af0f49b1f9d45d0a288e1d68))

## [0.5.7](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.6...v0.5.7) (2026-12-04)


### Bug Fixes

* embed the theme edge type with json_script, not safe_json ([af03a0a](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/af03a0a04f5fc7a84c76be80b98de2ea26e2e623))
* findings page lists findings with no KSI link (two searches, joined in plugin code) ([11579bd](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/11579bdd8e46f622ec702380b7d78c81431893b3))
* KSI panels read flat edges and list findings with no KSI link (requires tap 0.6.5) ([eb091ae](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/eb091aed6ffd3b4fc84c4ac23d737bcd90dcf864))
* read flat edges from their data lane; single-path findings queries ([7782526](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/7782526660536fc4f72dde4b6b524c3200428f75))
* read the live search shape in the findings panels; join themes on the declared edge type ([aed0094](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/aed0094cec9959ea1a1f02dc30606274bb377cce))
* require tap 0.6.5 for the paging and data-lane edge fixes the panels read ([3421af6](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/3421af6b0d13d7f4df90b310435bba5b1cea4ea9))

## [0.5.6](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.5...v0.5.6) (2026-12-03)


### Features

* show force (MUST / MAY) per class in the compliance view and indicator profile ([f6f97aa](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/f6f97aa5ca1365e304e183ee24428f77539154f6))
* show force (MUST / MAY) per class in the compliance view and indicator profile ([77b1f4b](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/77b1f4bc2f94c2dd9285cac591e086f54802f89a))


### Bug Fixes

* choose the search-result shape by key presence and fail closed; clear Codacy hits ([4857a02](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/4857a022508fac4b5b6c3cd7ae719bcc3ab41926))
* read gryphon results in both shapes in the indicator profile ([e1572f1](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/e1572f185c9f70f502c64781dfe2f5a0da44ed34))

## [0.5.5](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.4...v0.5.5) (2026-12-03)


### Bug Fixes

* apply top-level-force KSIs to Class A ([d94d136](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/d94d1369c373191e61bef13c165e5cde4d306958))
* apply top-level-force KSIs to Class A ([03dd3dd](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/03dd3dd7409a25a7d6c65f694b5a54f50cb02138))

## [0.5.4](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.3...v0.5.4) (2026-12-03)


### Bug Fixes

* fall back to the indicator statement only for a null class statement ([4984112](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/4984112a9779afaac1e01c8240ea7847a74f2954))
* follow FedRAMP's force_by_class release in the KSI pin and grid ([497004b](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/497004baa6895e43411b29904f0ccb455bb6175e))
* follow FedRAMP's force_by_class release in the KSI pin and grid ([0e8f825](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/0e8f8254c46f331412d7b4a17c4f6de19bf44cce))
* paint the active class's statement first; clear Codacy object-injection hits ([0cf15a1](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/0cf15a1f21be5fd5bf52584f5e898ee13bc4b980))

## [0.5.3](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.2...v0.5.3) (2026-12-03)


### Bug Fixes

* accept the optional issue link on an updated entry ([1b61033](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/1b61033e4840060e6d7cda694ec3ce6a9a933072))
* accept the optional issue link on an updated entry ([fd3542a](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/fd3542acdbfefb7f6699074c7735811a61613f72))
* assert the pin's formats, and require an https issue link ([6552875](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/6552875c3bb0e0c4f932134f2bba39917f908d0b))


### Documentation

* **spec:** record the format assertion and the https-only issue link ([47ac9e3](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/47ac9e35b5e945d393b231307816decdd9ecc7e6))

## [0.5.2](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.1...v0.5.2) (2026-12-03)


### Features

* cut over the KSI catalog collector to the run report (tap[#1447](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/issues/1447)) ([068e362](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/068e362f0af94247920d0ec650414dc449cbd7d9))
* cut over to the run report (tap[#1447](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/issues/1447)) ([8b5fb55](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/8b5fb553257e603c91e6833501a1b1cef675a6b6))
* require core v0.6.4, the run report's release ([c77a675](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/c77a6756e156ac4e305b3bb31323471af588c019))

## [0.5.1](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.5.0...v0.5.1) (2026-11-29)


### Bug Fixes

* **release:** record the hand-cut v0.5.0 in release-please's manifest ([4e6808b](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/4e6808badfc34bf2d68e6c5015300772406a946b))
* **release:** record the hand-cut v0.5.0 in release-please's manifest ([887dff4](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/887dff4b7a99dff2cd7dde36ce20ad01434bb5ec))

## [0.5.0](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.4.6...v0.5.0) (2026-11-29)


### ⚠ BREAKING CHANGES

* needs TAP >= 0.6.0 and compliance_core >= 0.9.0; a database holding the pre-reset chain must be reloaded.

### Features

* reset to one 0001_baseline at the TAP 0.6.0 floor ([19b04fd](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/19b04fddb96fd9c3126760ece7a4054fb8bcdb60))
* run configurations: the KSI catalog collector cut-over ([c35a008](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/c35a008876fc064eb2e115c15f7cf4e449274051))

## [0.4.6](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.4.5...v0.4.6) (2026-11-25)


### Bug Fixes

* ship the history event-time migration on the tap v0.5.0 floor ([79b2e52](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/79b2e52a085b336307562f609e73b383a12f2eba))
* ship the history event-time migration on the tap v0.5.0 floor ([bd129a9](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/bd129a91650ec2d057d9fc28f13fe2951fe1f251))

## [0.4.5](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.4.4...v0.4.5) (2026-11-25)


### Bug Fixes

* **grift:** write the format "1" header from core's build_header in the KSI catalog collector ([319bcc9](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/319bcc9c083e9e8e2ac9635e716a03669309a837))
* **grift:** write the format "1" header from core's build_header in the KSI catalog collector ([6f7264c](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/6f7264c4148b7b8ab77e95fdfd9f42f965aaf2dd))

## [0.4.4](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.4.3...v0.4.4) (2026-11-24)


### Features

* declare event time for every model (tap v0.4.7) ([f036dda](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/f036dda8d9b0becb200ec23ff2a93214bb42464d))
* declare event time for every model (tap v0.4.7) ([88ef58f](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/88ef58f36c3db619aacf888469386c08d1862f5f))
* tap v0.4.9 — spine copies migration, format "1" documents ([2531816](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/2531816be133e561598dd773495be7e6c3d840ca))
* tap v0.4.9 — spine copies migration, format "1" documents ([f8eb144](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/f8eb1448bb32692936d6cfaf229b63c21f50ee47))

## [0.4.3](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/compare/v0.4.2...v0.4.3) (2026-11-20)


### Bug Fixes

* **ci-record:** pin compliance_core v0.8.12, the release that carries its Dimension seed ([897f312](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/897f3129ce528158639f35735feba1615d5631ec))
* **ci-record:** pin compliance_core v0.8.12, the release that carries its Dimension seed ([51b3bef](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/51b3bef8a927e470e4028c3e977220f8adb70b35))
* **ksi:** gate grid-supplied theme icon URL to same-origin paths ([4a4aa12](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/4a4aa120880b68d6f011582d85ec80ac38eef4e5))
* **ksi:** gate grid-supplied theme icon URL to same-origin paths ([c175566](https://github.com/unified-systems-com/fedramp-20x-ksi-tap/commit/c175566b9f52595595452be28af68c357a81c483))
