# CHANGELOG


## v1.20.0 (2026-12-09)

### Bug Fixes

- **frontend**: Show material icons when offline
  ([`e3ec275`](https://github.com/Quenary/cardholder_pwa/commit/e3ec275f432420f31b8c6acc4ee3410647738aa6))

- **security**: Clear api cache on login
  ([`71bae9e`](https://github.com/Quenary/cardholder_pwa/commit/71bae9eb324290b610428f37fd8ea07c97caec29))

- **security**: One owner on concurrent registration
  ([`c40882b`](https://github.com/Quenary/cardholder_pwa/commit/c40882b299f246852e100fcc381ed7a1b70eef82))

### Features

- Card icon search with iconify api
  ([`ef59754`](https://github.com/Quenary/cardholder_pwa/commit/ef59754b6d4280e7f8c4fa6ae1fb8424afb3274e))

- **frontend**: Use the card color as the logo background
  ([`a175179`](https://github.com/Quenary/cardholder_pwa/commit/a175179481802a029c5388c28c2f254a068eb74c))

- **security**: Implement one-time setup token for first user (owner) registration
  ([`dad6584`](https://github.com/Quenary/cardholder_pwa/commit/dad6584788682dc4eb7bb929143ab2d241fca1a4))


## v1.19.0 (2026-11-23)

### Bug Fixes

- **backend**: Store password recovery codes as a sha256
  ([`6de27c0`](https://github.com/Quenary/cardholder_pwa/commit/6de27c0ef4730b52c85f151f2d53e35cdbdf6579))

### Documentation

- Env.example reverse proxy configuration and allowed IPs
  ([`32b89a2`](https://github.com/Quenary/cardholder_pwa/commit/32b89a220003f08ce083216323c25a33fd685fc5))

- Short readme, separate docs for codes, roles, 2FA and encryption, other docs updates
  ([`c6514e3`](https://github.com/Quenary/cardholder_pwa/commit/c6514e3ad7cb3e3bfca6ec92df444f21f1e87a20))

### Features

- TOTP two-factor authentication
  ([`085aaca`](https://github.com/Quenary/cardholder_pwa/commit/085aacae9634fde543d525536501cfd9ef37f54a))


## v1.18.0 (2026-11-16)

### Features

- **i18n**: Add Japanese translation
  ([`c834a80`](https://github.com/Quenary/cardholder_pwa/commit/c834a80e3e3d128919685080a30851b835279195))


## v1.17.0 (2026-10-27)

### Features

- **i18n**: Add Dutch translation by @Darkguver
  ([`3eef78f`](https://github.com/Quenary/cardholder_pwa/commit/3eef78f7e797a5b68a83dafec9690ed707f53d9a))


## v1.16.0 (2026-10-27)

### Bug Fixes

- **scanner**: Stop probing every rear camera on each Safari open
  ([`8417c0b`](https://github.com/Quenary/cardholder_pwa/commit/8417c0be9ad562d02658e8ab8214ddc5e2372222))

### Features

- **scanner**: Add Tapirscan as a decoder between native and zxing
  ([`00a94b5`](https://github.com/Quenary/cardholder_pwa/commit/00a94b5afc35a6b7d6b7a72496606ec92ffa5485))

### Performance Improvements

- **scanner**: Load Tapirscan once per page, while the camera starts
  ([`ffa5000`](https://github.com/Quenary/cardholder_pwa/commit/ffa50009635bc78eccb3497ccd80d52f2855b094))


## v1.15.0 (2026-10-21)

### Bug Fixes

- **backend**: Store refresh tokens as a sha256
  ([`ba702d8`](https://github.com/Quenary/cardholder_pwa/commit/ba702d8ecdf345b0b762020696829f61687774d7))

- **frontend**: Fall back to en-US when the browser locale has no data
  ([`4f125d0`](https://github.com/Quenary/cardholder_pwa/commit/4f125d07fc51563cb56f06a46de9be2e3e88a702))

- **i18n**: Plainer english for sign out and the admin dates
  ([`7dc43c2`](https://github.com/Quenary/cardholder_pwa/commit/7dc43c26ba992788ba15caee214cfe2c1f40e3dc))

### Build System

- **deps**: Urllib3 2.8.0 and virtualenv 21.14.11 (advisories)
  ([`210c45c`](https://github.com/Quenary/cardholder_pwa/commit/210c45c730e1c8b3bd641d684edafd7c04f51066))

### Documentation

- New screenshots, current feature list, and how to answer a share
  ([`6628fff`](https://github.com/Quenary/cardholder_pwa/commit/6628fff2326e81d145fc5a8bcf2de757ea5e1b56))

### Features

- **frontend**: Lay the card list out as a two-column wallet grid
  ([`7015412`](https://github.com/Quenary/cardholder_pwa/commit/701541276ff14892f984ec220552cc3bc35e2857))

- **frontend**: Let each device choose small cards in a grid or large ones
  ([`0055062`](https://github.com/Quenary/cardholder_pwa/commit/00550629d6f1e5a67ac06a2429ddb69a31421555))


## v1.14.0 (2026-10-02)

### Bug Fixes

- **backend**: Answer a recovery request the same whether or not the email is known
  ([`81b834b`](https://github.com/Quenary/cardholder_pwa/commit/81b834b92e389829a2d818723ef1d8a1fe981ccb))

- **backend**: Identify the caller by id rather than by username in the access token
  ([`99198e7`](https://github.com/Quenary/cardholder_pwa/commit/99198e751a96a5a3b0d4e0c69d9a05f5d47675af))

- **backend**: Refuse an empty username
  ([`d433b81`](https://github.com/Quenary/cardholder_pwa/commit/d433b8164d21b5a7c9ad886fdbc19c0f5826e41c))

- **backend**: Rotate a refresh token atomically
  ([`d7c1335`](https://github.com/Quenary/cardholder_pwa/commit/d7c1335f194318598a1918b20738bbc391bfe4b1))

- **backend**: Treat usernames and emails as the same whatever their case
  ([`b8efa9d`](https://github.com/Quenary/cardholder_pwa/commit/b8efa9d53913b2b930fb4ddb9598846a94675839))

- **frontend**: Refresh the tokens under a Web Lock, and share them between tabs
  ([`7055415`](https://github.com/Quenary/cardholder_pwa/commit/7055415d9772ca64158835379ab4816e4c1a88b5))

### Features

- **backend**: Count the cards shared with the caller, for a badge
  ([`ed3a1eb`](https://github.com/Quenary/cardholder_pwa/commit/ed3a1ebbb1e76fa63b262275f75276fa6a664af6))

- **backend**: Let the recipient accept or decline a shared card
  ([`8e13033`](https://github.com/Quenary/cardholder_pwa/commit/8e13033d721ac8e509229ee32a2d7b5b96b4f626))

- **frontend**: Answer a shared card, and see how others answered
  ([`c7a5af8`](https://github.com/Quenary/cardholder_pwa/commit/c7a5af82b64ec2d3a454661d5dbf6ff3973257b5))

### Performance Improvements

- **frontend**: Refresh the pending-shares badge less often, from the count
  ([`f784a69`](https://github.com/Quenary/cardholder_pwa/commit/f784a6986116809f9f1a9734acb224065559402b))


## v1.13.1 (2026-10-01)

### Bug Fixes

- **backend**: Answer PATCH /cards/{id} with the public card schema
  ([`dec2443`](https://github.com/Quenary/cardholder_pwa/commit/dec24436cd234545743e4663794e3eb36a0d9382))

- **backend**: Enforce the 8-character password minimum in the API
  ([`aa69143`](https://github.com/Quenary/cardholder_pwa/commit/aa69143013c58ec1bc15ba90224046fd274bbe9f))

- **backend**: Escape the reset link and code in the HTML password email
  ([`7193978`](https://github.com/Quenary/cardholder_pwa/commit/7193978d23b91f3a4f50efd80c637b44e825a520))

- **backend**: Only let /logout revoke the caller's own refresh token
  ([`7f61bb2`](https://github.com/Quenary/cardholder_pwa/commit/7f61bb29f96bcc5d5d46c498a4aa3ca3d23a08e9))

- **backend**: Refuse null for required card fields instead of failing with a 500
  ([`abb3a56`](https://github.com/Quenary/cardholder_pwa/commit/abb3a5689cb96ccba998a78b6777aebd2bea8e37))

- **backend**: Revoke pending recovery codes when the password or email changes
  ([`e079d01`](https://github.com/Quenary/cardholder_pwa/commit/e079d01a6515459b829259b98e9fdf959ac1a9e5))

- **backend**: Stop bcrypt 5 turning passwords over 72 bytes into a 500
  ([`0408e5d`](https://github.com/Quenary/cardholder_pwa/commit/0408e5da3e0f5316723dfc6328c216b2ff7ff83f))

### Build System

- **deps**: Bump the actions group with 2 updates
  ([`692957b`](https://github.com/Quenary/cardholder_pwa/commit/692957bd3a7a205df104f1b2538cd05d9f5f8b7c))

- **deps**: Bump the backend group with 2 updates
  ([`8114d18`](https://github.com/Quenary/cardholder_pwa/commit/8114d18a6b4f5e4204be7f7bde8fa42cc7685ef1))

- **deps**: Bump the backend group with 9 updates
  ([`5cd9971`](https://github.com/Quenary/cardholder_pwa/commit/5cd9971e26169af77b1cdbf63ac1123ed7073f0d))


## v1.13.0 (2026-09-10)

### Bug Fixes

- **backend**: Delete the logo files of a deleted account
  ([`8693d9b`](https://github.com/Quenary/cardholder_pwa/commit/8693d9bf500457f483ab34a29d78b2d430e4ed3a))

- **backend**: Keep the cleanup task running after an error
  ([`311f66f`](https://github.com/Quenary/cardholder_pwa/commit/311f66f34257da7dcce8fa685f2fd5412e3fc993))

- **backend**: Require the current password to change a username
  ([`9830702`](https://github.com/Quenary/cardholder_pwa/commit/983070263a37390d5a76f99b1fef151c953ebd89))

- **frontend**: Clear cached account data on logout
  ([`9b48f47`](https://github.com/Quenary/cardholder_pwa/commit/9b48f47abff2e9e7236302abee11e3be6aa0d2ae))

- **frontend**: Retry a 401 with the token another request just fetched
  ([`6cb934d`](https://github.com/Quenary/cardholder_pwa/commit/6cb934d8b628f225c84185e3aebb842dfc20488f))

- **i18n**: Translate the card sharing strings into french
  ([`7081419`](https://github.com/Quenary/cardholder_pwa/commit/7081419229215ecaaddfae11e27d90bf2fba7dec))

### Build System

- Stop copying env files into the image
  ([`5563ad3`](https://github.com/Quenary/cardholder_pwa/commit/5563ad39c91cbd3ec438ff04d621737a211e3c8f))

- Watch dependencies with dependabot
  ([`a854059`](https://github.com/Quenary/cardholder_pwa/commit/a854059f85504d16dd3576ac42d83bbcd3a814e3))

### Documentation

- Fix the language links in the readme
  ([`e810e6e`](https://github.com/Quenary/cardholder_pwa/commit/e810e6e4284c91ad078999d416d02cec73d4aab4))

- Translate the readme into french, spanish, german and italian
  ([`9473d25`](https://github.com/Quenary/cardholder_pwa/commit/9473d25985047c6053e215a80a55038e1df2ec1c))

### Features

- **backend**: Bound the length of card fields
  ([`b7efd06`](https://github.com/Quenary/cardholder_pwa/commit/b7efd0672a382b3fb9fe200172399282569ab407))

- **backend**: Paginate the share user directory
  ([`ddfccda`](https://github.com/Quenary/cardholder_pwa/commit/ddfccda63b7b9d8ae819d990654a2f8b36395600))

- **i18n**: Add spanish, german and italian
  ([`d3fc773`](https://github.com/Quenary/cardholder_pwa/commit/d3fc773da885649a71b731c26462892ffee70c10))

### Performance Improvements

- **db**: Index cards.user_id and drop the primary key indexes
  ([`2e93dd7`](https://github.com/Quenary/cardholder_pwa/commit/2e93dd72064ceeea9c139fde8d6a07bd877a5c37))

- **db**: Put sqlite in WAL mode
  ([`03479ac`](https://github.com/Quenary/cardholder_pwa/commit/03479ace5de2ff3a3c00cbf33091fe33486b3cc7))

- **nginx**: Compress assets and cache hashed files
  ([`78c1990`](https://github.com/Quenary/cardholder_pwa/commit/78c1990e37f464242ead81cd1f6493ad7056f997))


## v1.12.0 (2026-09-03)

### Features

- Implement card sharing functionality
  ([`846d930`](https://github.com/Quenary/cardholder_pwa/commit/846d930850a4dfb7f0adedd8f75ade0c10a4bc9f))


## v1.11.0 (2026-09-01)

### Bug Fixes

- **frontend**: Keep the wanted resolution out of choosing a camera
  ([`026e282`](https://github.com/Quenary/cardholder_pwa/commit/026e28269d65bfaee9839c0b6ca4ccf081020194))

- **frontend**: Scan with a camera that can actually focus
  ([`6657430`](https://github.com/Quenary/cardholder_pwa/commit/6657430641672c9d6b9f70d1871bfefa97a4f571))

### Features

- **frontend**: Let the scanner switch the camera light on
  ([`c06367e`](https://github.com/Quenary/cardholder_pwa/commit/c06367ea2c09c5044af619f043e108ffef5842fb))

- **frontend**: Recover from a camera that will not open, and name the ones that do
  ([`2a20fe8`](https://github.com/Quenary/cardholder_pwa/commit/2a20fe81bbbbe910b529ab1ae646896c8452a2fe))

- **frontend**: Scan without asking which engine to use
  ([#57](https://github.com/Quenary/cardholder_pwa/pull/57),
  [`14aa805`](https://github.com/Quenary/cardholder_pwa/commit/14aa8059cdcad22d4fa7dd9f9c5b91f46b3dca43))

- **frontend**: Scan without asking which engine to use
  ([`f5871cf`](https://github.com/Quenary/cardholder_pwa/commit/f5871cf50053709a27e417405724cd24a51d4eed))

- **frontend**: Show where to aim, and confirm a read by touch
  ([`6b9d908`](https://github.com/Quenary/cardholder_pwa/commit/6b9d9089bb848bfcec67016b7d6c65fca4501d0a))


## v1.10.1 (2026-08-27)

### Bug Fixes

- Explicitly send a filename so iOS PWA logo uploads are not rejected
  ([#56](https://github.com/Quenary/cardholder_pwa/pull/56),
  [`5f12169`](https://github.com/Quenary/cardholder_pwa/commit/5f121692b79e45d4c7e7b972c13ccd372f2c359a))


## v1.10.0 (2026-08-27)

### Bug Fixes

- **backend**: Require the current password to change credentials
  ([#52](https://github.com/Quenary/cardholder_pwa/pull/52),
  [`59a6dee`](https://github.com/Quenary/cardholder_pwa/commit/59a6deeea2e6145c019c75d35a1a8121a8cffc16))

- **ci**: Pin GitPython to unblock semantic-release
  ([`f84d030`](https://github.com/Quenary/cardholder_pwa/commit/f84d0300db4331b17fd9609019ccc30e41dcc782))

- **frontend**: Default to the rear camera the platform grants
  ([#51](https://github.com/Quenary/cardholder_pwa/pull/51),
  [`1352db7`](https://github.com/Quenary/cardholder_pwa/commit/1352db747717195b99d1bbbf1f7623827f3d9dcb))

- **frontend**: Show an error when the password confirmation does not match
  ([#50](https://github.com/Quenary/cardholder_pwa/pull/50),
  [`c2112b6`](https://github.com/Quenary/cardholder_pwa/commit/c2112b6b47f76fccfea95e8a972c2e4f673de8f4))

- **i18n**: Spelling and agreement in the french translation
  ([#54](https://github.com/Quenary/cardholder_pwa/pull/54),
  [`8d50835`](https://github.com/Quenary/cardholder_pwa/commit/8d50835ddfd4d4000b297dd339013a3587b67663))

### Features

- **frontend**: Try the other scanner when the first reads nothing
  ([#53](https://github.com/Quenary/cardholder_pwa/pull/53),
  [`e7ab897`](https://github.com/Quenary/cardholder_pwa/commit/e7ab897d849ab9fdc38c110c561b44b77f35c384))


## v1.9.0 (2026-08-21)

### Features

- Optional per-card logos, with SVG support by @thomasbonr
  ([`f0c3cee`](https://github.com/Quenary/cardholder_pwa/commit/f0c3ceede6a878b4b7a6757fa32e95de609b3e37))


## v1.8.2 (2026-06-26)

### Bug Fixes

- **build**: Use node 24, drop armv7
  ([`a75b2b2`](https://github.com/Quenary/cardholder_pwa/commit/a75b2b2acd1a8e7bf4867d4ebe85918422c84d45))


## v1.8.1 (2026-06-26)

### Bug Fixes

- **backend**: Smtp implicit/explicit tls
  ([`7aa7e91`](https://github.com/Quenary/cardholder_pwa/commit/7aa7e918c82b491c3679ed5338beb5841a31fbb5))


## v1.8.0 (2025-11-08)

### Features

- **ci**: Multi-platform build
  ([`2e30271`](https://github.com/Quenary/cardholder_pwa/commit/2e30271154ff2cef73ba8d79df97d9ca107d7d7e))


## v1.7.0 (2025-07-13)

### Features

- **frontend**: Preserve code color inversion
  ([`4081f0b`](https://github.com/Quenary/cardholder_pwa/commit/4081f0bd371e4518bb2ba03e17373aec88936fd9))


## v1.6.1 (2025-07-05)

### Bug Fixes

- **backend**: Fix used_at date format (to naive dt)
  ([`a5f7d35`](https://github.com/Quenary/cardholder_pwa/commit/a5f7d35b1ad7a89b05779a1bc379aae11de27e61))


## v1.6.0 (2025-07-05)

### Bug Fixes

- **frontend**: Card favorite button prevents click on code
  ([`4014720`](https://github.com/Quenary/cardholder_pwa/commit/40147204313d6adc52717fac6be101110e891c32))

### Documentation

- Update readme
  ([`31c5744`](https://github.com/Quenary/cardholder_pwa/commit/31c57443463f06876d86b5f820ca38958a406338))

### Features

- **backend**: Added card is_favorite and used_at
  ([`62f9094`](https://github.com/Quenary/cardholder_pwa/commit/62f9094db3abdb4ffb41ea688ecf6c3388229876))

- **frontend**: Add favorite cards
  ([`8241cb5`](https://github.com/Quenary/cardholder_pwa/commit/8241cb509241d7b191711eea6fc4098cff80739d))

- **frontend**: Cards sorting and filtering
  ([`a5e41f3`](https://github.com/Quenary/cardholder_pwa/commit/a5e41f335515ab86f68b93e7441d7b6b170a5b44))


## v1.5.10 (2025-07-01)

### Bug Fixes

- **ci**: Move fetch and reset of main to build job to get latest commit with CHANGELOG.md
  ([`4c630a0`](https://github.com/Quenary/cardholder_pwa/commit/4c630a0b85cdb595312d97f3714b5bcaeb0cf24a))


## v1.5.9 (2025-07-01)

### Bug Fixes

- **ci**: Add fetch and reset of main after semantic-release to get latest commit with CHANGELOG.md
  ([`fdb03f2`](https://github.com/Quenary/cardholder_pwa/commit/fdb03f24070f86b179ef160d5165f82955be0ae7))


## v1.5.8 (2025-07-01)

### Bug Fixes

- Older CHANGELOG.md in image because of fetch-depth in build job
  ([`236469b`](https://github.com/Quenary/cardholder_pwa/commit/236469b05603b72cef39198c97946b22b26bc2ad))


## v1.5.7 (2025-06-30)

### Bug Fixes

- **frontend**: Sw caching and updating
  ([`47a937f`](https://github.com/Quenary/cardholder_pwa/commit/47a937fd15540e1a0f1ded154f9fa548fa6df67b))


## v1.5.6 (2025-06-30)

### Bug Fixes

- **backend**: Unicorn listen on 0.0.0.0
  ([`a796a34`](https://github.com/Quenary/cardholder_pwa/commit/a796a341d8c05a71f28a481d96c04e1572bea744))


## v1.5.5 (2025-06-30)

### Bug Fixes

- **backend**: Suitable create status codes (201)
  ([`05bf03d`](https://github.com/Quenary/cardholder_pwa/commit/05bf03d1e144193f1738e78a59dd0b0af89d3270))


## v1.5.4 (2025-06-29)

### Performance Improvements

- **frontend**: Replace toSignal with selectSignal
  ([`fa246bb`](https://github.com/Quenary/cardholder_pwa/commit/fa246bb651916d4b3fbdb0da65b8162ba8b3eae6))


## v1.5.3 (2025-06-27)


## v1.5.2 (2025-06-26)

### Bug Fixes

- **frontend**: Version compare with changelog
  ([`f707248`](https://github.com/Quenary/cardholder_pwa/commit/f707248d6878c06e62b54fefbe83dc81440ec721))


## v1.5.1 (2025-06-26)

### Bug Fixes

- After update changelog may have been loaded from cache
  ([`ae71d18`](https://github.com/Quenary/cardholder_pwa/commit/ae71d1848bf01b398541a9e410923c40868e2db6))


## v1.5.0 (2025-06-26)

### Bug Fixes

- **backend**: Null env var in public settings
  ([`895c82d`](https://github.com/Quenary/cardholder_pwa/commit/895c82d8cd10649dbdcbdd29d0dd01bf2570f73a))

- **frontend**: Disable sign-up button if registration disabled
  ([`99e7321`](https://github.com/Quenary/cardholder_pwa/commit/99e732165d5a31569d1c2746a109bbb73d38925b))

### Features

- **backend**: Added public settings endpoint
  ([`110c8e1`](https://github.com/Quenary/cardholder_pwa/commit/110c8e145ca05a96a06fb9d8b943a37dbea975ec))

- **backend**: Env var to disable smtp
  ([`078ce3c`](https://github.com/Quenary/cardholder_pwa/commit/078ce3c79565768a5067d39fbce22027ea329dd7))

- **frontend**: Add app public settings
  ([`18b14aa`](https://github.com/Quenary/cardholder_pwa/commit/18b14aa10e634360af2dc96bc1f71c3e22e0d47b))

- **frontend**: Disable password recovery button by env var
  ([`6bc8201`](https://github.com/Quenary/cardholder_pwa/commit/6bc8201ece691bf1a3dde25abcbc2b5c62c80dff))


## v1.4.2 (2025-06-26)

### Bug Fixes

- **frontend**: Changelog dialog may appear before update dialog
  ([`1d9d43b`](https://github.com/Quenary/cardholder_pwa/commit/1d9d43bf678be6f7eb71b6ae8b01ec7d4d5e3008))


## v1.4.1 (2025-06-26)

### Bug Fixes

- Copy CHANGELOG.md to frontend
  ([`43b6d46`](https://github.com/Quenary/cardholder_pwa/commit/43b6d466a8c1bd398d79f027a7804deda272f2ff))


## v1.4.0 (2025-06-26)

### Bug Fixes

- Remove backend/frontend versions
  ([`59d05f4`](https://github.com/Quenary/cardholder_pwa/commit/59d05f48e849872dd2833580953e318f1c736859))

- **frontend**: Safer json from storage
  ([`3a5f1b2`](https://github.com/Quenary/cardholder_pwa/commit/3a5f1b218b2fefb5319514b72f60762de4fceb12))

### Features

- Add changelog on frontend
  ([`79b97b3`](https://github.com/Quenary/cardholder_pwa/commit/79b97b353a4c2684fb518fb7ad375f789e9fba57))

- **frontend**: Add changelog dialog after update
  ([`09940fe`](https://github.com/Quenary/cardholder_pwa/commit/09940fe0ff7359c6b09e99c58cb885fe8e882e2c))


## v1.3.0 (2025-06-25)

### Features

- Add alt scanner (quagga2) ([#26](https://github.com/Quenary/cardholder_pwa/pull/26),
  [`d3240b4`](https://github.com/Quenary/cardholder_pwa/commit/d3240b4c8057497b990db422c71b3c31b48edb7a))


## v1.2.0 (2025-06-23)

### Features

- Card description in code dialog ([#25](https://github.com/Quenary/cardholder_pwa/pull/25),
  [`d027397`](https://github.com/Quenary/cardholder_pwa/commit/d027397ae169b110ac948d6cdd125fce80251b2e))


## v1.1.0 (2025-06-23)

### Features

- **backend**: Add delay on login, reg, recovery requests
  ([#24](https://github.com/Quenary/cardholder_pwa/pull/24),
  [`ca68bb6`](https://github.com/Quenary/cardholder_pwa/commit/ca68bb603c14133a36f46dc4d8d9dc005b7ecf22))


## v1.0.0 (2025-06-23)

- Initial Release
