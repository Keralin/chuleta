# Changelog

## [0.4.3](https://github.com/Keralin/chuleta/compare/v0.4.2...v0.4.3) (2026-12-31)


### Bug Fixes

* **press:** reuse the last club list when the lineups index is down ([#32](https://github.com/Keralin/chuleta/issues/32)) ([aa8d4ff](https://github.com/Keralin/chuleta/commit/aa8d4ff78d249508d3f2badc1c2e37e744bc56bb))

## [0.4.2](https://github.com/Keralin/chuleta/compare/v0.4.1...v0.4.2) (2026-12-09)


### Bug Fixes

* **news:** parse every futbolfantasy news layout ([#30](https://github.com/Keralin/chuleta/issues/30)) ([b58c001](https://github.com/Keralin/chuleta/commit/b58c00151629994e83843ca9324a2f8ed4473b5b))

## [0.4.1](https://github.com/Keralin/chuleta/compare/v0.4.0...v0.4.1) (2026-12-04)


### Bug Fixes

* **calendario:** print kickoffs on the Madrid clock ([#28](https://github.com/Keralin/chuleta/issues/28)) ([b8e9488](https://github.com/Keralin/chuleta/commit/b8e948853432db9ae156f50bc3189cbdfad475b9))

## [0.4.0](https://github.com/Keralin/chuleta/compare/v0.3.0...v0.4.0) (2026-12-04)


### Features

* **alinear:** simulate sales and buys with --sin and --con ([#26](https://github.com/Keralin/chuleta/issues/26)) ([51ee32a](https://github.com/Keralin/chuleta/commit/51ee32abd4d08a45e238af754d72a117a829bd1a))
* **trading:** show when each listing expires ([#24](https://github.com/Keralin/chuleta/issues/24)) ([1dfee7d](https://github.com/Keralin/chuleta/commit/1dfee7dced669851270c2fe9c39562d2531845e9))


### Bug Fixes

* **http:** do not cache empty scrapes ([#22](https://github.com/Keralin/chuleta/issues/22)) ([a5991d7](https://github.com/Keralin/chuleta/commit/a5991d70eccec121f88f067c7d11e8eb592bb8fc))
* **sniper:** read the auction cycle from system listings only ([#23](https://github.com/Keralin/chuleta/issues/23)) ([adf4e7a](https://github.com/Keralin/chuleta/commit/adf4e7a446c422b24bbc132fe518001f4b487bce))
* **trend:** read the recent rate in mercado and ignore intraday drift ([#25](https://github.com/Keralin/chuleta/issues/25)) ([379fa21](https://github.com/Keralin/chuleta/commit/379fa21d30a2396e8dab9d93e432995a86602210))

## [0.3.0](https://github.com/Keralin/chuleta/compare/v0.2.4...v0.3.0) (2026-12-04)


### Features

* **fixtures:** rate the next three gameweeks per club ([#21](https://github.com/Keralin/chuleta/issues/21)) ([c18e105](https://github.com/Keralin/chuleta/commit/c18e10500303681f152d2ff3645002a34461479e))


### Bug Fixes

* **injury:** settle press injury tags with the club news ([#19](https://github.com/Keralin/chuleta/issues/19)) ([a5b60b0](https://github.com/Keralin/chuleta/commit/a5b60b054f5e6ab0d0f0a45d7d8c891983ea8a13))

## [0.2.4](https://github.com/Keralin/chuleta/compare/v0.2.3...v0.2.4) (2026-11-27)


### Bug Fixes

* match press odds by club and keep the sniper cron right across DST ([#17](https://github.com/Keralin/chuleta/issues/17)) ([2284155](https://github.com/Keralin/chuleta/commit/2284155b367fde198f1d15db2ae61917ce58559f))

## [0.2.3](https://github.com/Keralin/chuleta/compare/v0.2.2...v0.2.3) (2026-11-21)


### Bug Fixes

* **trading:** pair each sale with its own buy so rebought players show as held ([#15](https://github.com/Keralin/chuleta/issues/15)) ([2106428](https://github.com/Keralin/chuleta/commit/2106428113aaf55108d77f5de7b09b321b997af6))

## [0.2.2](https://github.com/Keralin/chuleta/compare/v0.2.1...v0.2.2) (2026-10-24)


### Bug Fixes

* **alinear:** read blank press odds from the player page ([#13](https://github.com/Keralin/chuleta/issues/13)) ([fff2de3](https://github.com/Keralin/chuleta/commit/fff2de31d40930876360dfaaaafcceace797d759))
* **mercado:** count offers on listings put up by managers ([#12](https://github.com/Keralin/chuleta/issues/12)) ([d41a9bd](https://github.com/Keralin/chuleta/commit/d41a9bd1d7155dbfb49e3df9f24faad383394bcd))

## [0.2.1](https://github.com/Keralin/chuleta/compare/v0.2.0...v0.2.1) (2026-10-05)


### Bug Fixes

* read the press injury tag as a doubt, not as a status ([#10](https://github.com/Keralin/chuleta/issues/10)) ([3af182d](https://github.com/Keralin/chuleta/commit/3af182dd950f11f9f037ef3cee2f6a3a463b8495))


### Documentation

* manual for working on and operating chuleta ([#9](https://github.com/Keralin/chuleta/issues/9)) ([501148d](https://github.com/Keralin/chuleta/commit/501148dce5c0e60aabb746b6d6fd16476d3f0e92))

## [0.2.0](https://github.com/Keralin/chuleta/compare/v0.1.0...v0.2.0) (2026-10-04)


### Features

* blend 3 seasons of historical points into lineup scoring ([1bcffd0](https://github.com/Keralin/chuleta/commit/1bcffd09a6bcbe953153bfd1a5513ab281a07714))
* rival value rate, clause damage and the gameweek calendar ([a635e2c](https://github.com/Keralin/chuleta/commit/a635e2c303b249ad3028ebc55dac83f5cc492d85))
* **sniper:** nunca dejar un tope redondo ([62581b1](https://github.com/Keralin/chuleta/commit/62581b189e9ff23c708c1b53497853e5cd77f40e))
* valores y rivales, los dos informes diarios como comandos ([9e82ca2](https://github.com/Keralin/chuleta/commit/9e82ca2352500a581ba4edc67c06e6bf0e0bc1cd))
* **valores:** warn about our own injuries in the daily value report ([1864252](https://github.com/Keralin/chuleta/commit/1864252f9b815d56a089eac522f4864d328b86cb))


### Bug Fixes

* **cash:** count manager-to-manager transfers in the cash estimate ([994f64b](https://github.com/Keralin/chuleta/commit/994f64b26ace9ef03673a70c15ae999461a3918d))
* **ci:** tag releases v0.2.0, not chuleta-v0.2.0 ([02173bc](https://github.com/Keralin/chuleta/commit/02173bc12e0a0fce1631d6d9f3b3d3c5314ae51f))
* read today's value from the API and clause windows in hours ([987589b](https://github.com/Keralin/chuleta/commit/987589b6d0924860a5f100df433c156c7dd0d534))
* **scout:** veto players the press has injured but the API still calls ok ([a8efe83](https://github.com/Keralin/chuleta/commit/a8efe83bb079f9c44880824e90125767c3ab8d81))
* **values:** price the exit on the machine's real 90-110% roll ([1ead3b9](https://github.com/Keralin/chuleta/commit/1ead3b9))


### Documentation

* align the example table ([f50af20](https://github.com/Keralin/chuleta/commit/f50af2019ac8853dbc26a9fe53ce952d9ccdf17e))
* document valores and rivales in both languages ([8205941](https://github.com/Keralin/chuleta/commit/8205941a0b2d5628083b7b4845ff6b3705c96f26))
* drop the league nod ([9d13b2f](https://github.com/Keralin/chuleta/commit/9d13b2f3570296a3acff63cc353831b21a40b8e8))
* plain Spanish tagline, drop 'mesa de trading' ([f3734c6](https://github.com/Keralin/chuleta/commit/f3734c6989078b6c5b75f6b5f41d0848c4dedd59))
* quick links between the Spanish and English sections of the README ([c71c5fc](https://github.com/Keralin/chuleta/commit/c71c5fc0185af41c34fc20e973c89ade7a097b8e))
* thanks section and a few emoji ([5689ab3](https://github.com/Keralin/chuleta/commit/5689ab32d912546b69b280321f310e716c5877aa))
* trim example caption ([21d4e3e](https://github.com/Keralin/chuleta/commit/21d4e3e1129c8f383021f5d63178c500da137427))
